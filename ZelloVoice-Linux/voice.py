"""Linux Zello voice sender with optional channel playback."""
import argparse
import asyncio
import base64
from collections import deque
from contextlib import ExitStack
import getpass
import itertools
import json
import math
import os
from pathlib import Path
import struct
import sys
import time

import codecs
import secrets
import tempfile

from token_client import AUTH_FIELDS, validate_auth, obtain_token, TokenError

import av
import numpy as np
import sounddevice as sd
from websockets.asyncio.client import connect

RATE = 48000
MS = 20
SAMPLES = RATE * MS // 1000
HEADER = base64.b64encode(struct.pack("<HBB", RATE, 1, MS)).decode()


PREFIX = b"ZELLO-AESGCM-LOCAL-KEY-1:"
LEGACY_PREFIX = b"ZELLO-AESGCM-SCRYPT-1:"
ACCOUNT_PROTECTION = "local-key-v1"
FIELDS = ("username", "password", "channelname")
OPTIONAL_FIELDS = ("token",) + AUTH_FIELDS
AUDIO_FIELDS = ("input", "output", "speakerout")


def validate(account):
    if not isinstance(account, dict) or not set(FIELDS).issubset(account) or set(account).difference(FIELDS + OPTIONAL_FIELDS + AUDIO_FIELDS):
        raise ValueError("Import requires username, password and channelname plus authentication settings.")
    for key in FIELDS:
        if not isinstance(account[key], str) or not account[key].strip():
            raise ValueError(f"Missing value for {key}.")
    for key in ("input", "output"):
        if key in account and account[key] and not (
                isinstance(account[key], str) and account[key].isascii() and account[key].isdecimal()):
            raise ValueError(f"{key} must be an audio device number or blank.")
    if "speakerout" in account and account["speakerout"].lower() not in ("true", "false"):
        raise ValueError("speakerout must be true or false.")
    return validate_auth(account)


def import_account(raw):
    if raw.startswith((PREFIX, LEGACY_PREFIX)):
        raise ValueError("This import file contains encrypted data. Fill the provided import.txt with credentials.")
    encoding = "utf-16" if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) else "utf-8-sig"
    account = {}
    for n, line in enumerate(raw.decode(encoding).splitlines(), 1):
        if not line.strip():
            continue
        key, separator, value = line.partition(":")
        key = key.strip().lower()
        if not separator or key not in FIELDS + OPTIONAL_FIELDS + AUDIO_FIELDS or key in account:
            raise ValueError(f"Invalid or duplicate field on line {n}.")
        account[key] = value.removeprefix(" ") if key == "password" else value.strip()
    return validate(account)


def protect(account, key):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = secrets.token_bytes(12)
    encrypted = AESGCM(key).encrypt(nonce, json.dumps(account).encode(), PREFIX)
    return base64.b64encode(nonce + encrypted).decode("ascii")


def unlock(encoded, key):
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    try:
        blob = base64.b64decode(encoded, validate=True)
        if len(key) != 32 or len(blob) < 29:
            raise ValueError()
        nonce, ciphertext = blob[:12], blob[12:]
        return validate(json.loads(AESGCM(key).decrypt(nonce, ciphertext, PREFIX)))
    except (InvalidTag, ValueError, json.JSONDecodeError):
        raise ValueError("Could not unlock the saved account. Check that config.json and config.key belong together.")


def load_or_create_key(path):
    path = Path(path)
    try:
        key = path.read_bytes()
    except FileNotFoundError:
        key = secrets.token_bytes(32)
        fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
        temp = Path(temp_name)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(key)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, path)
        except BaseException:
            try:
                os.close(fd)
            except OSError:
                pass
            temp.unlink(missing_ok=True)
            raise
    if len(key) != 32:
        raise ValueError(f"The local account key {path} is invalid. Rerun setup with import.txt.")
    try:
        os.chmod(path, 0o600)
    except OSError as exc:
        raise ValueError(f"Could not restrict permissions on local account key {path}: {exc}")
    return key


def load_key(path):
    path = Path(path)
    if not path.exists():
        raise ValueError(f"Local account key {path} is missing. Restore it with config.json or rerun setup with import.txt.")
    return load_or_create_key(path)


def atomic_write(path, content):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
        os.chmod(path, 0o600)
    finally:
        temp.unlink(missing_ok=True)


def devices(direction):
    hosts = sd.query_hostapis()
    return {i: [hosts[d["hostapi"]]["name"], d["name"]]
            for i, d in enumerate(sd.query_devices())
            if d[f"max_{direction}_channels"]}


def choose(direction, selected=None):
    table = devices(direction)
    if not table:
        raise ValueError(f"No Linux {direction} audio devices are available.")
    choice = None
    if selected is not None:
        value = str(selected).strip()
        if value.isascii() and value.isdecimal() and int(value) in table:
            choice = int(value)
        else:
            shown = value if value else "(blank)"
            print(f"Imported {direction} device {shown} is not available on this PC.")
    if choice is None:
        print(f"Available {direction} devices:")
        for i, (host, name) in table.items():
            print(f"{i:3}  {host} | {name}")
        while True:
            value = input(f"Select {direction} device number: ").strip()
            if value.isascii() and value.isdecimal() and int(value) in table:
                choice = int(value)
                break
            print("That number is not in the list. Choose one of the devices shown above.")
    value = table[choice]
    if list(table.values()).count(value) != 1:
        raise ValueError("Duplicate device names. Select another host API or rename the device.")
    return value


def resolve(direction, name):
    matches = [i for i, label in devices(direction).items() if label == name]
    if len(matches) != 1:
        raise ValueError(f"Cannot uniquely find {direction} device {name}. Run setup again.")
    return matches[0]


class Audio:
    def __init__(self):
        self.frames = deque(maxlen=150)
        self.playback = deque(maxlen=200)
        self.remainder = b""
        self.overruns = 0

    def open(self, stack, cfg):
        self.enabled = cfg["speaker_out"]
        if type(self.enabled) is not bool:
            raise ValueError("speaker_out must be true or false")
        if self.enabled:
            target = resolve("output", cfg["audio_output"])
            self.channels = min(2, sd.query_devices(target)["max_output_channels"])
            stack.enter_context(sd.RawOutputStream(device=target, samplerate=RATE,
                channels=self.channels, blocksize=SAMPLES, dtype="int16", callback=self.play))
        source = resolve("input", cfg["audio_input"])
        stack.enter_context(sd.RawInputStream(device=source, samplerate=RATE, channels=1,
            blocksize=SAMPLES, dtype="int16", callback=self.capture))

    def capture(self, data, count, timing, status):
        frame = bytes(data)
        if status.input_overflow or len(self.frames) == self.frames.maxlen:
            self.overruns += 1
        self.frames.append(frame)

    def play(self, output, count, timing, status):
        needed = count * 2
        mono = bytearray(self.remainder)
        while len(mono) < needed:
            try:
                mono.extend(self.playback.popleft())
            except IndexError:
                mono.extend(bytes(needed - len(mono)))
                break
        self.remainder = bytes(mono[needed:])
        samples = mono[:needed]
        if self.channels == 2:
            samples = np.frombuffer(samples, "<i2").repeat(2).tobytes()
        output[:] = samples


class RemoteVoice:
    def __init__(self):
        self.codec = av.CodecContext.create("opus", "r")
        self.converter = av.AudioResampler(format="s16", layout="mono", rate=RATE)

    def decode(self, encoded):
        for frame in self.codec.decode(av.Packet(encoded)):
            for pcm in self.converter.resample(frame):
                yield pcm.to_ndarray().tobytes()


def encoder():
    codec = av.CodecContext.create("libopus", "w")
    codec.sample_rate = RATE
    codec.layout = "mono"
    codec.format = "s16"
    codec.bit_rate = 24000
    codec.options = {"application": "voip", "frame_duration": str(MS)}
    codec.open()
    return codec


def packet(codec, data, stream_id):
    pcm = np.frombuffer(data, "<i2").reshape(1, SAMPLES)
    frame = av.AudioFrame.from_ndarray(pcm, format="s16", layout="mono")
    frame.sample_rate = RATE
    prefix = struct.pack(">BII", 1, stream_id, 0)
    return [prefix + bytes(p) for p in codec.encode(frame)]


async def session(ws, cfg, credentials, audio):
    channel = cfg["channel"]
    ids = itertools.count(1)
    pending = {}
    online = asyncio.Event()

    async def receive():
        streams = {}
        async for message in ws:
            if isinstance(message, bytes):
                if audio.enabled and len(message) > 9 and message[0] == 1:
                    stream_id = struct.unpack_from(">I", message, 1)[0]
                    decoder = streams.get(stream_id)
                    if decoder is not None:
                        try:
                            audio.playback.extend(decoder.decode(message[9:]))
                        except av.error.InvalidDataError:
                            print("Skipped invalid incoming audio packet.", file=sys.stderr)
                continue
            obj = json.loads(message)
            if obj.get("command") == "on_channel_status" and obj.get("channel", "").casefold() == channel.casefold():
                if obj.get("status") != "online":
                    raise RuntimeError("Channel offline: " + str(obj.get("error", channel)))
                online.set()
            elif obj.get("command") == "on_stream_start" and audio.enabled:
                if (obj.get("type") == "audio" and obj.get("codec") == "opus"
                        and obj.get("channel", "").casefold() == channel.casefold()
                        and obj.get("from", "").casefold() != credentials["username"].casefold()):
                    streams[obj["stream_id"]] = RemoteVoice()
            elif obj.get("command") == "on_stream_stop":
                streams.pop(obj.get("stream_id"), None)
            elif obj.get("seq") in pending:
                future = pending[obj["seq"]]
                if not future.done():
                    future.set_result(obj)
        raise ConnectionError("Zello closed the connection")

    async def command(name, **fields):
        seq = next(ids)
        future = asyncio.get_running_loop().create_future()
        pending[seq] = future
        try:
            await ws.send(json.dumps(dict(command=name, seq=seq, **fields)))
            reply = await asyncio.wait_for(future, 10)
            if not reply.get("success"):
                raise RuntimeError(f"{name}: {reply.get('error', 'request declined')}")
            return reply
        finally:
            pending.pop(seq, None)

    async def send():
        await command("logon", channels=[channel], **credentials)
        await asyncio.wait_for(online.wait(), 15)
        print(f"Ready on {channel}. Press Ctrl+C to stop.", flush=True)
        audio.frames.clear()
        recent = deque(maxlen=1 + math.ceil(cfg["preroll_ms"] / MS))
        threshold = 32768 * 10 ** (cfg["vox_dbfs"] / 20)
        stream = None
        quiet = 0
        last_overruns = audio.overruns
        while True:
            if audio.overruns != last_overruns:
                print("Audio overrun; capture lost samples.", file=sys.stderr)
                last_overruns = audio.overruns
            if not audio.frames:
                await asyncio.sleep(.005)
                continue
            data = audio.frames.popleft()
            pcm = np.frombuffer(data, "<i2").astype(np.float32)
            voiced = np.sqrt(np.mean(pcm * pcm)) >= threshold
            if stream is None:
                recent.append(data)
                if not voiced:
                    continue
                codec = encoder()
                reply = await command("start_stream", channel=channel, type="audio",
                    codec="opus", codec_header=HEADER, packet_duration=MS)
                stream = reply["stream_id"]
                frames = list(recent)
                recent.clear()
                print("Sending announcement", flush=True)
            else:
                frames = [data]
            for captured in frames:
                for payload in packet(codec, captured, stream):
                    await ws.send(payload)
            quiet = 0 if voiced else quiet + MS
            if quiet >= cfg["hang_ms"]:
                await ws.send(json.dumps(dict(command="stop_stream", seq=next(ids),
                    stream_id=stream, channel=channel)))
                stream = None
                print("Announcement ended", flush=True)
            await asyncio.sleep(0)

    tasks = [asyncio.create_task(f()) for f in (receive, send)]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def run(cfg, audio, key_path):
    account = None
    if "protected_account" in cfg:
        if cfg.get("account_protection") != ACCOUNT_PROTECTION:
            raise ValueError("This account uses the older password-at-startup format. "
                             "Run ./voice.sh --setup --import import.txt once to enable unattended startup.")
        account_key = load_key(key_path)
        account = unlock(cfg["protected_account"], account_key)
        credentials = dict(username=account["username"], password=account["password"],
                           auth_token=account.get("token", ""))
        cfg = dict(cfg, channel=account["channelname"])
    else:
        credentials = dict(username=cfg["username"],
            password=os.getenv("ZELLO_PASSWORD") or getpass.getpass("Zello password: "),
            auth_token=os.getenv("ZELLO_TOKEN") or getpass.getpass("Zello auth token: "))
    token_delay = 5
    while True:
        try:
            if account is not None:
                credentials["auth_token"] = await asyncio.to_thread(obtain_token, account)
            token_delay = 5
            async with connect("wss://zello.io/ws", open_timeout=15) as ws:
                await session(ws, cfg, credentials, audio)
        except TokenError as exc:
            print(f"{exc} Retrying in {token_delay} seconds.", flush=True)
            await asyncio.sleep(token_delay)
            token_delay = min(token_delay * 2, 60)
            continue
        except (OSError, TimeoutError, ConnectionError) as exc:
            print(f"Connection interrupted ({type(exc).__name__}). Retrying in 5 seconds.", flush=True)
        except Exception as exc:
            from websockets.exceptions import ConnectionClosed
            if not isinstance(exc, ConnectionClosed):
                raise
            print("Connection closed. Retrying in 5 seconds.", flush=True)
        await asyncio.sleep(5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup", action="store_true")
    parser.add_argument("--import", dest="import_path", type=Path)
    parser.add_argument("action", nargs="?", choices=["devices", "setup", "run", "monitor-test"])
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    args = parser.parse_args()
    if args.setup:
        if args.action:
            parser.error("Specify --setup or a positional command.")
        args.action = "setup"
    if not args.action or (args.import_path and args.action != "setup"):
        parser.error("Use --setup --import FILE to import credentials.")
    if args.import_path and args.import_path.resolve() == args.config.resolve():
        parser.error("The import file and settings file must be different.")
    if args.action == "devices":
        for direction in ("input", "output"):
            print(direction.upper())
            for idx, (host, name) in devices(direction).items():
                print(f"{idx:3}  {host} | {name}")
        return
    cfg = json.loads(args.config.read_text(encoding="utf-8-sig"))
    if args.action == "setup":
        if not args.import_path:
            parser.error("Linux setup requires --import import.txt.")
        if not args.import_path.exists():
            raise FileNotFoundError(args.import_path)
        if args.import_path.resolve() == args.config.resolve():
            parser.error("Import file and settings file must be different.")
        account = import_account(args.import_path.read_bytes())
        cfg["audio_input"] = choose("input", account.get("input"))
        if "output" in account or devices("output"):
            cfg["audio_output"] = choose("output", account.get("output"))
        else:
            cfg["audio_output"] = None
        cfg["speaker_out"] = account.get("speakerout", "false").lower() == "true"
        if cfg["speaker_out"] and not cfg["audio_output"]:
            raise ValueError("No playback device is available.")
        key_path = args.config.with_suffix(".key")
        account_key = load_or_create_key(key_path)
        cfg["protected_account"] = protect(account, account_key)
        cfg["account_protection"] = ACCOUNT_PROTECTION
        cfg.pop("username", None)
        cfg.pop("channel", None)
        atomic_write(args.config, (json.dumps(cfg, indent=2) + "\n").encode())
        print("Setup saved. Account information is encrypted in config.json; config.key is restricted to this Linux user.")
        print("No password is required to run, including after an unattended reboot. Keep config.json and config.key together.")
        print("Use ./voice.sh run to start your instance.")
        print("Use ./voice.sh monitor-test to check the selected input level locally without connecting to Zello.")
        return
    if not (-100 <= cfg["vox_dbfs"] <= 0 and 0 <= cfg["preroll_ms"] <= 2000
            and MS <= cfg["hang_ms"] <= 10000):
        raise ValueError("Check vox_dbfs, preroll_ms and hang_ms in config")
    audio = Audio()
    with ExitStack() as stack:
        audio.open(stack, dict(cfg, speaker_out=False) if args.action == "monitor-test" else cfg)
        if args.action == "run":
            asyncio.run(run(cfg, audio, args.config.with_suffix(".key")))
        else:
            print("Local audio test. Speak into the input. Ctrl+C stops.")
            while True:
                time.sleep(.25)
                peak = max((int(np.abs(np.frombuffer(b, "<i2").astype(np.int32)).max())
                            for b in list(audio.frames)), default=0)
                audio.frames.clear()
                print(f"Input peak {20 * math.log10(max(peak, 1) / 32768):6.1f} dBFS", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        sys.exit(f"Error: {exc}")
