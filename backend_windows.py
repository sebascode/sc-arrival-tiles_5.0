"""Lo que depende del sistema, en Windows: Administrador de credenciales, clave Run y procesos."""
import ctypes, os, pathlib, subprocess, sys, time, winreg
from ctypes import wintypes

NEEDS_PASSPHRASE_FIELD = True
CAN_UPDATE = True
RESTART_HINT = "revisa el registro en %LOCALAPPDATA%\\arrival-titles"
REJECTED_HINT = "escribe la actual en el configurador"
TARGET = "arrival-titles/telemetry"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "ArrivalTitles"
GAME = "starcitizen.exe"

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)


def config_dir():
    return pathlib.Path(os.environ["APPDATA"]) / "arrival-titles"


def runtime_dir():
    path = pathlib.Path(os.environ["LOCALAPPDATA"]) / "arrival-titles"
    path.mkdir(parents=True, exist_ok=True)
    return path


# --- passphrase -----------------------------------------------------------

class CREDENTIAL(ctypes.Structure):
    _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD), ("TargetName", wintypes.LPWSTR),
                ("Comment", wintypes.LPWSTR), ("LastWritten", wintypes.FILETIME),
                ("CredentialBlobSize", wintypes.DWORD), ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
                ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD),
                ("Attributes", ctypes.c_void_p), ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR)]


advapi32.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                               ctypes.POINTER(ctypes.POINTER(CREDENTIAL))]
advapi32.CredWriteW.argtypes = [ctypes.POINTER(CREDENTIAL), wintypes.DWORD]
advapi32.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
advapi32.CredFree.argtypes = [ctypes.c_void_p]


def passphrase(target=TARGET):
    found = ctypes.POINTER(CREDENTIAL)()
    if not advapi32.CredReadW(target, 1, 0, ctypes.byref(found)):
        return ""
    try:
        c = found.contents
        return ctypes.string_at(c.CredentialBlob, c.CredentialBlobSize).decode("utf-8")
    finally:
        advapi32.CredFree(found)


def save_passphrase(value, target=TARGET):
    blob = value.encode("utf-8")
    buffer = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
    c = CREDENTIAL(Type=1, TargetName=target, CredentialBlobSize=len(blob),
                   CredentialBlob=ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte)), Persist=2,
                   UserName="arrival-titles")
    return bool(advapi32.CredWriteW(ctypes.byref(c), 0))


def delete_passphrase(target=TARGET):
    advapi32.CredDeleteW(target, 1, 0)


# --- procesos ---------------------------------------------------------------

class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.Process32FirstW.argtypes = kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                ctypes.POINTER(wintypes.DWORD)]
kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
kernel32.CreateMutexW.restype = wintypes.HANDLE


def _processes():
    """(nombre en minúsculas, pid) de todo lo que está corriendo."""
    snapshot = kernel32.CreateToolhelp32Snapshot(2, 0)
    entry = PROCESSENTRY32W(dwSize=ctypes.sizeof(PROCESSENTRY32W))
    try:
        more = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            yield entry.szExeFile.lower(), entry.th32ProcessID
            more = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)


def game_running():
    return any(name == GAME for name, _ in _processes())


def _image(handle):
    name, size = ctypes.create_unicode_buffer(32768), wintypes.DWORD(32768)
    ok = kernel32.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(size))
    return name.value.lower() if ok else ""


def is_app_process(pid):
    """El pid sigue vivo y es este mismo ejecutable."""
    handle = kernel32.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        return code.value == 259 and _image(handle) == sys.executable.lower()
    finally:
        kernel32.CloseHandle(handle)


def _pid(name):
    try:
        return int((runtime_dir() / f"{name}.pid").read_text())
    except (OSError, ValueError):
        return 0


def single_instance(name):
    """False si ya hay otro proceso en ese modo. Guarda el pid para poder cerrarlo."""
    handle = kernel32.CreateMutexW(None, False, f"Local\\ArrivalTitles.{name}")
    if ctypes.get_last_error() == 183:
        return False
    single_instance.handle = handle  # vive lo que el proceso
    (runtime_dir() / f"{name}.pid").write_text(str(os.getpid()))
    return True


def stop(name):
    pid = _pid(name)
    if pid and pid != os.getpid() and is_app_process(pid):
        _kill(pid)


def stop_all():
    """Cierra cualquier copia del programa, esté instalada donde esté."""
    for name, pid in list(_processes()):
        if name == "arrivaltitles.exe" and pid != os.getpid():
            _kill(pid)


def _kill(pid):
    handle = kernel32.OpenProcess(0x0001 | 0x1000 | 0x00100000, False, pid)
    if handle:
        kernel32.TerminateProcess(handle, 0)
        kernel32.WaitForSingleObject(handle, 5000)
        kernel32.CloseHandle(handle)


def wait_for_exit(pid):
    handle = kernel32.OpenProcess(0x00100000, False, pid)
    if handle:
        kernel32.WaitForSingleObject(handle, 30000)
        kernel32.CloseHandle(handle)


def install_dir():
    return pathlib.Path(sys.executable).parent


def installed_by_msi():
    return (install_dir() / "msi.txt").exists()


# --- actualizaciones ---------------------------------------------------------

def _launch(args):
    subprocess.Popen(args, creationflags=0x00000008 | 0x00000200, close_fds=True)


def update(found):
    """Baja la versión nueva y deja que ella sustituya a esta. Quien llama debe salir."""
    import updater
    new = updater.download(found, runtime_dir() / "update")
    (runtime_dir() / "update-attempt.txt").write_text(found[0], encoding="utf-8")
    if installed_by_msi():  # el MSI cierra lo que corre; al acabar, o si falla, se vuelve a arrancar
        subprocess.Popen(f'cmd /c "msiexec /i "{new}" /qn /norestart & "{sys.executable}" --start"',
                         creationflags=0x08000000, close_fds=True)
        return
    stop("watch")
    stop("run")
    _launch([str(new / "ArrivalTitles.exe"), "--apply", str(install_dir()), str(os.getpid())])


def apply_update(target, pid, start=True):
    """Lo ejecuta la versión nueva, desde la carpeta de descarga."""
    import updater
    wait_for_exit(pid)
    code = 0
    try:
        updater.install(install_dir(), target)
    except OSError as e:
        (runtime_dir() / "update-error.txt").write_text(f"{updater.VERSION}: {e}", encoding="utf-8")
        code = 1
    if start:  # también si falló: vuelve a arrancar lo que había
        _launch([str(pathlib.Path(target) / "ArrivalTitles.exe"), "--watch" if autostart_enabled() else "--run"])
    return code


def auto_update():
    """Desde el vigilante, con el juego cerrado. True si hay que salir."""
    import settings
    import updater
    if not getattr(sys, "frozen", False) or not settings.load()["auto_update"]:
        return False
    if is_app_process(_pid("configure")):
        return False
    try:
        found = updater.check(asset=updater.MSI if installed_by_msi() else updater.ZIP)
        tried = runtime_dir() / "update-attempt.txt"
        # una sola vez por versión: si falló, queda el botón del configurador
        if not found or (tried.exists() and tried.read_text("utf-8") == found[0]):
            return False
        update(found)
        return True
    except Exception as e:  # sin red o descarga rota: se reintenta más tarde
        (runtime_dir() / "update.log").write_text(repr(e), encoding="utf-8")
        return False


def command(mode):
    if getattr(sys, "frozen", False):
        return [sys.executable, mode]
    return [sys.executable, str(pathlib.Path(__file__).with_name("main_windows.py")), mode]


def spawn(mode):
    subprocess.Popen(command(mode), creationflags=0x00000008 | 0x00000200, close_fds=True)


# --- arranque ---------------------------------------------------------------

def _run_value():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, RUN_NAME)[0]
    except OSError:
        return ""


def autostart_enabled():
    return _run_value().endswith("--watch")


def _set_run(mode):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, subprocess.list2cmdline(command(mode)))


def set_autostart(on):
    try:
        _set_run("--watch" if on else "--run")
    except OSError:
        return False
    stop("watch")
    if on:
        if not game_running():
            stop("run")
        spawn("--watch")
    else:
        spawn("--run")
    return True


def restart():
    stop("run")
    if not autostart_enabled() or game_running():
        spawn("--run")
    return True


def uninstall():
    """Quita el arranque, cierra lo que corre y borra la passphrase."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, RUN_NAME)
    except OSError:
        pass
    stop_all()
    delete_passphrase()


def start():
    """Tras instalar: si ya estaba puesto el arranque, apunta aquí y vuelve a arrancar."""
    value = _run_value()
    if value:
        mode = "--watch" if value.endswith("--watch") else "--run"
        _set_run(mode)
        spawn(mode)


def watch():
    """El programa solo corre mientras Star Citizen está abierto."""
    if not single_instance("watch"):
        return
    running, next_check = None, 0
    while True:
        now = game_running()
        if not now and time.monotonic() >= next_check:
            next_check = time.monotonic() + 6 * 3600
            if auto_update():
                return
        if now != running:
            if now:
                spawn("--run")
            else:
                stop("run")
            running = now
        time.sleep(10)


def notify(text):
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QApplication, QStyle, QSystemTrayIcon
    icon = QSystemTrayIcon(QApplication.instance().style().standardIcon(QStyle.SP_MessageBoxWarning))
    icon.show()
    icon.showMessage("Arrival Titles", text)
    loop = QEventLoop()
    QTimer.singleShot(6000, loop.quit)
    loop.exec()
