"""Capture du son du PC (ce qui sort dans le casque ou les haut-parleurs) par WASAPI en mode « loopback ».

Aucune dépendance en plus de Jarvis : comtypes (déjà installé pour UI Automation), numpy et sounddevice.
Le premier échantillon est daté (horloge murale) pour le caler sur la vidéo de ffmpeg.
"""

from __future__ import annotations

import ctypes
import threading
import time
import wave
from ctypes import POINTER, Structure, byref, c_int, c_int64, c_uint32, c_uint64, c_ulong, c_ushort, c_void_p

import comtypes
import numpy as np
from comtypes import COMMETHOD, GUID, HRESULT, IUnknown


class WAVEFORMATEX(Structure):
    _fields_ = [("wFormatTag", c_ushort), ("nChannels", c_ushort), ("nSamplesPerSec", c_ulong),
                ("nAvgBytesPerSec", c_ulong), ("nBlockAlign", c_ushort), ("wBitsPerSample", c_ushort),
                ("cbSize", c_ushort)]


class IAudioCaptureClient(IUnknown):
    _iid_ = GUID("{C8ADBD64-E71E-48a0-A4DE-185C395CD317}")
    _methods_ = [
        COMMETHOD([], HRESULT, "GetBuffer", (["out"], POINTER(c_void_p), "ppData"),
                  (["out"], POINTER(c_uint32), "pNumFramesToRead"), (["out"], POINTER(c_ulong), "pdwFlags"),
                  (["out"], POINTER(c_uint64), "pu64DevicePosition"), (["out"], POINTER(c_uint64), "pu64QPCPosition")),
        COMMETHOD([], HRESULT, "ReleaseBuffer", (["in"], c_uint32, "NumFramesRead")),
        COMMETHOD([], HRESULT, "GetNextPacketSize", (["out"], POINTER(c_uint32), "pNumFramesInNextPacket")),
    ]


class IAudioClient(IUnknown):
    _iid_ = GUID("{1CB9AD4C-DBFA-4c32-B178-C2F568A703B2}")
    _methods_ = [
        COMMETHOD([], HRESULT, "Initialize", (["in"], c_int, "ShareMode"), (["in"], c_ulong, "StreamFlags"),
                  (["in"], c_int64, "hnsBufferDuration"), (["in"], c_int64, "hnsPeriodicity"),
                  (["in"], POINTER(WAVEFORMATEX), "pFormat"), (["in"], c_void_p, "AudioSessionGuid")),
        COMMETHOD([], HRESULT, "GetBufferSize", (["out"], POINTER(c_uint32), "pNumBufferFrames")),
        COMMETHOD([], HRESULT, "GetStreamLatency", (["out"], POINTER(c_int64), "phnsLatency")),
        COMMETHOD([], HRESULT, "GetCurrentPadding", (["out"], POINTER(c_uint32), "pNumPaddingFrames")),
        COMMETHOD([], HRESULT, "IsFormatSupported", (["in"], c_int, "ShareMode"),
                  (["in"], POINTER(WAVEFORMATEX), "pFormat"), (["out"], POINTER(POINTER(WAVEFORMATEX)), "ppClosest")),
        COMMETHOD([], HRESULT, "GetMixFormat", (["out"], POINTER(POINTER(WAVEFORMATEX)), "ppDeviceFormat")),
        COMMETHOD([], HRESULT, "GetDevicePeriod", (["out"], POINTER(c_int64), "phnsDefault"),
                  (["out"], POINTER(c_int64), "phnsMinimum")),
        COMMETHOD([], HRESULT, "Start"),
        COMMETHOD([], HRESULT, "Stop"),
        COMMETHOD([], HRESULT, "Reset"),
        COMMETHOD([], HRESULT, "SetEventHandle", (["in"], c_void_p, "eventHandle")),
        COMMETHOD([], HRESULT, "GetService", (["in"], POINTER(GUID), "riid"),
                  (["out"], POINTER(POINTER(IUnknown)), "ppv")),
    ]


class IMMDevice(IUnknown):
    _iid_ = GUID("{D666063F-1587-4E43-81F1-B948E807363F}")
    _methods_ = [
        COMMETHOD([], HRESULT, "Activate", (["in"], POINTER(GUID), "iid"), (["in"], c_ulong, "dwClsCtx"),
                  (["in"], c_void_p, "pActivationParams"), (["out"], POINTER(POINTER(IUnknown)), "ppInterface")),
        COMMETHOD([], HRESULT, "OpenPropertyStore", (["in"], c_ulong, "stgmAccess"),
                  (["out"], POINTER(c_void_p), "ppProperties")),
        COMMETHOD([], HRESULT, "GetId", (["out"], POINTER(ctypes.c_wchar_p), "ppstrId")),
        COMMETHOD([], HRESULT, "GetState", (["out"], POINTER(c_ulong), "pdwState")),
    ]


class IMMDeviceEnumerator(IUnknown):
    _iid_ = GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
    _methods_ = [
        COMMETHOD([], HRESULT, "EnumAudioEndpoints", (["in"], c_int, "dataFlow"), (["in"], c_ulong, "dwStateMask"),
                  (["out"], POINTER(c_void_p), "ppDevices")),
        COMMETHOD([], HRESULT, "GetDefaultAudioEndpoint", (["in"], c_int, "dataFlow"), (["in"], c_int, "role"),
                  (["out"], POINTER(POINTER(IMMDevice)), "ppEndpoint")),
    ]


CLSID_MMDeviceEnumerator = GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
_LOOPBACK = 0x00020000
_SILENT = 0x2
_FLOAT = GUID("{00000003-0000-0010-8000-00AA00389B71}")


class LoopbackRecorder:
    """start() puis stop() : écrit un WAV 16 bits du son rendu sur la sortie par défaut."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.first_wall: float | None = None   # heure murale (time.time) du premier échantillon
        self.rate = 0
        self.channels = 0
        self._chunks: list[np.ndarray] = []
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._error: BaseException | None = None
        self._thread = threading.Thread(target=self._run, daemon=True, name="loopback")
        self._keepalive = None

    def start(self) -> None:
        # Un flux silencieux sur la sortie : WASAPI livre alors des paquets en continu (pas de trou dans le son).
        import sounddevice as sd
        self._keepalive = sd.OutputStream(samplerate=48000, channels=2, dtype="float32",
                                          callback=lambda out, *a: out.fill(0))
        self._keepalive.start()
        self._thread.start()
        self._ready.wait(5)
        if self._error:
            raise self._error

    def stop(self) -> str:
        self._stop.set()
        self._thread.join(5)
        if self._keepalive:
            self._keepalive.stop()
            self._keepalive.close()
        audio = np.concatenate(self._chunks) if self._chunks else np.zeros((0, max(self.channels, 1)), np.float32)
        pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
        with wave.open(self.path, "wb") as w:
            w.setnchannels(max(self.channels, 1))
            w.setsampwidth(2)
            w.setframerate(self.rate or 48000)
            w.writeframes(pcm.tobytes())
        return self.path

    def _run(self) -> None:
        comtypes.CoInitialize()
        try:
            enum = comtypes.CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_ALL)
            device = enum.GetDefaultAudioEndpoint(0, 1)  # eRender, eMultimedia
            client = device.Activate(byref(IAudioClient._iid_), comtypes.CLSCTX_ALL, None).QueryInterface(IAudioClient)
            fmt = client.GetMixFormat()
            wf = fmt.contents
            self.rate, self.channels = wf.nSamplesPerSec, wf.nChannels
            block = wf.nBlockAlign
            bits = wf.wBitsPerSample
            is_float = wf.wFormatTag == 3 or (wf.wFormatTag == 0xFFFE and bits == 32)
            client.Initialize(0, _LOOPBACK, 10_000_000, 0, fmt, None)
            capture = client.GetService(byref(IAudioCaptureClient._iid_)).QueryInterface(IAudioCaptureClient)
            offset = time.time() - time.perf_counter()  # perf_counter et la position QPC de WASAPI : même horloge
            client.Start()
            self._ready.set()
            written = None  # position (en trames) du prochain échantillon attendu
            while not self._stop.is_set():
                time.sleep(0.005)
                while capture.GetNextPacketSize():
                    data, frames, flags, devpos, qpc = capture.GetBuffer()
                    if self.first_wall is None:
                        self.first_wall = qpc * 1e-7 + offset
                        written = devpos
                    if devpos > written:  # trou (rien n'était rendu) : on comble par du silence
                        self._chunks.append(np.zeros((devpos - written, self.channels), np.float32))
                        written = devpos
                    if flags & _SILENT or not data:
                        chunk = np.zeros((frames, self.channels), np.float32)
                    else:
                        raw = ctypes.string_at(data, frames * block)
                        if is_float:
                            chunk = np.frombuffer(raw, "<f4").reshape(-1, self.channels).copy()
                        else:
                            chunk = np.frombuffer(raw, "<i2").reshape(-1, self.channels).astype(np.float32) / 32768
                    self._chunks.append(chunk)
                    written += frames
                    capture.ReleaseBuffer(frames)
            client.Stop()
        except BaseException as exc:  # noqa: BLE001 - remonté au thread principal
            self._error = exc
            self._ready.set()
        finally:
            comtypes.CoUninitialize()


if __name__ == "__main__":
    import sys
    rec = LoopbackRecorder(sys.argv[1] if len(sys.argv) > 1 else "loopback_test.wav")
    rec.start()
    time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 3)
    print(rec.stop(), rec.rate, rec.channels, rec.first_wall)
