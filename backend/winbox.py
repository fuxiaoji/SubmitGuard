"""Run pdfLaTeX in a capability-free Windows AppContainer. No host TeX fallback."""

import ctypes as C
import os
import shutil
import subprocess
import tempfile
from ctypes import wintypes as W
from pathlib import Path

K = C.WinDLL("kernel32", use_last_error=True)
U = C.WinDLL("userenv", use_last_error=True)
A = C.WinDLL("advapi32", use_last_error=True)
P = C.c_void_p
D = W.DWORD
S = C.c_size_t


class SI(C.Structure):
    _fields_ = [
        ("cb", D),
        ("reserved", P),
        ("desktop", P),
        ("title", P),
        ("spec", D * 8),
        ("show", W.WORD),
        ("n", W.WORD),
        ("r", P),
        ("stdin", P),
        ("stdout", P),
        ("stderr", P),
        ("attrs", P),
    ]


class PI(C.Structure):
    _fields_ = [("process", P), ("thread", P), ("pid", D), ("tid", D)]


class CAPS(C.Structure):
    _fields_ = [("sid", P), ("caps", P), ("count", D), ("reserved", D)]


CACHE = Path(os.environ["LOCALAPPDATA"]) / "SubmitGuard" / "tex-2026-v2"
SID = P()
profile = P()
U.CreateAppContainerProfile(
    "SubmitGuard.PdfTeX.v2", "SubmitGuard PDF worker", "No capabilities", None, 0, C.byref(profile)
)
assertion = U.DeriveAppContainerSidFromAppContainerName("SubmitGuard.PdfTeX.v2", C.byref(SID))
if assertion:
    raise OSError("AppContainer SID unavailable")
s = W.LPWSTR()
if not A.ConvertSidToStringSidW(SID, C.byref(s)):
    raise C.WinError(C.get_last_error())


def grant(folder, access):
    subprocess.run(
        ["icacls", str(folder), "/grant", f"*{s.value}:(OI)(CI){access}"],
        capture_output=True,
        check=True,
    )


def prepare():
    exe = shutil.which("pdflatex") or next(
        iter(sorted(Path("C:/texlive").glob("*/bin/windows/pdflatex.exe"), reverse=True)), None
    )
    if not exe:
        raise RuntimeError("未找到 TeX Live")
    root = Path(exe).resolve().parents[2]
    if not (root / "texmf-dist").is_dir():
        raise RuntimeError("需要 TeX Live 发行版")
    if (CACHE / "ready").exists():
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    grant(CACHE, "RX")
    for sub in [
        "bin/windows",
        "texmf-dist/web2c",
        "texmf-dist/tex/latex",
        "texmf-dist/tex/generic",
        "texmf-dist/tex/plain",
        "texmf-dist/fonts/tfm",
        "texmf-dist/fonts/type1",
        "texmf-dist/fonts/enc",
        "texmf-dist/fonts/vf",
        "texmf-dist/fonts/map",
        "texmf-var/fonts/map",
        "texmf-var/web2c/pdftex",
        "texmf-dist/tex/context/base/mkii",
    ]:
        if not (root / sub).is_dir():
            continue
        cmd = ["robocopy", str(root / sub), str(CACHE / sub)]
        if sub == "bin/windows":
            cmd += ["*.dll", "pdflatex.exe", "pdftex.exe"]
        result = subprocess.run(
            cmd + ["/E", "/R:1", "/W:1", "/MT:8", "/NFL", "/NDL", "/NJH", "/NJS"], capture_output=True
        )
        if result.returncode >= 8:
            raise OSError("TeX cache copy failed: " + sub)
    for sub in ["texmf-dist/ls-R", "texmf-var/ls-R", "texmf.cnf"]:
        if (root / sub).is_file():
            shutil.copyfile(root / sub, CACHE / sub)
    (CACHE / "ready").write_text("Private read-only TeX runtime for AppContainer")


def launch(folder, args, timeout, runtime):
    caps = CAPS(SID, None, 0, 0)
    size = S()
    K.InitializeProcThreadAttributeList(None, 1, 0, C.byref(size))
    buf = C.create_string_buffer(size.value)
    if not K.InitializeProcThreadAttributeList(buf, 1, 0, C.byref(size)):
        raise C.WinError(C.get_last_error())
    pi = PI()
    try:
        if not K.UpdateProcThreadAttribute(
            buf, 0, 0x20009, C.byref(caps), S(C.sizeof(caps)), None, None
        ):
            raise C.WinError(C.get_last_error())
        si = SI()
        si.cb = C.sizeof(si)
        si.attrs = C.addressof(buf)
        import msvcrt

        f = (folder / "process.txt").open("wb")
        stream = msvcrt.get_osfhandle(f.fileno())
        os.set_handle_inheritable(stream, True)
        si.spec[7] = 0x100
        si.stdout = stream
        si.stderr = stream
        exe = str(runtime / "bin/windows/pdflatex.exe")
        cmd = C.create_unicode_buffer(subprocess.list2cmdline([exe] + args))
        env = {
            "SystemRoot": os.environ["SystemRoot"],
            "PATH": str(runtime / "bin/windows") + ";" + os.environ["SystemRoot"] + "\\System32",
            "TMP": str(folder),
            "TEMP": str(folder),
            "USERPROFILE": str(folder),
            "TEXMFHOME": str(folder),
            "openin_any": "p",
            "openout_any": "p",
            "shell_escape": "f",
            "MKTEXPK": "0",
            "MKTEXFMT": "0",
        }
        env.update(
            {
                k: os.environ[k]
                for k in (
                    "APPDATA",
                    "LOCALAPPDATA",
                    "SystemDrive",
                    "windir",
                    "ProgramData",
                    "ALLUSERSPROFILE",
                    "USERPROFILE",
                    "ProgramFiles",
                    "ProgramFiles(x86)",
                    "PUBLIC",
                    "USERNAME",
                    "COMSPEC",
                )
                if k in os.environ
            }
        )
        block = C.create_unicode_buffer(
            "".join(f"{k}={v}\0" for k, v in sorted(env.items(), key=lambda p: p[0].lower())) + "\0"
        )
        if not K.CreateProcessW(
            exe, cmd, None, None, True, 0x08080400, block, str(folder), C.byref(si), C.byref(pi)
        ):
            raise C.WinError(C.get_last_error())
        if K.WaitForSingleObject(P(pi.process), timeout * 1000) != 0:
            K.TerminateProcess(P(pi.process), 1)
            K.WaitForSingleObject(P(pi.process), 3000)
            raise TimeoutError("编译超时")
        code = D()
        K.GetExitCodeProcess(P(pi.process), C.byref(code))
        return code.value
    finally:
        if "f" in locals():
            f.close()
        K.DeleteProcThreadAttributeList(buf)
        if pi.thread:
            K.CloseHandle(P(pi.thread))
        if pi.process:
            K.CloseHandle(P(pi.process))


def run(folder, args, timeout):
    # Single local worker. Do not expose any original folder to the restricted SID.
    prepare()
    drive = next(c + ":" for c in "ZYXWVUTSRQPONMLK" if not K.GetLogicalDrives() & (1 << (ord(c) - 65)))
    subprocess.run(["subst", drive, str(CACHE)], check=True, capture_output=True)
    try:
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            runtime = Path(drive + "/")
            work = runtime / Path(tmp).name
            shutil.copytree(folder, work, dirs_exist_ok=True)
            grant(work, "M")
            subprocess.run(
                ["icacls", str(work), "/setintegritylevel", "(OI)(CI)L"], capture_output=True, check=True
            )
            code = launch(work, args, timeout, runtime)
            for ext in ("pdf", "log", "aux", "out", "toc", "txt"):
                for out in work.glob("*." + ext):
                    if out.is_file() and not out.is_symlink() and out.stat().st_size < 40000000:
                        shutil.copyfile(out, folder / out.name)
            return code
    finally:
        subprocess.run(["subst", drive, "/D"], capture_output=True)


if __name__ == "__main__":
    prepare()
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "main.tex").write_text(r"\documentclass{article}\begin{document}Test\end{document}")
        print(run(d, ["-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "main.tex"], 15))
        print([x.name for x in d.iterdir()])
        print((d / "process.txt").read_text(errors="ignore")[:1500])
        if (d / "main.log").exists():
            print((d / "main.log").read_text(errors="ignore")[-1300:])
