"""Entrada del ejecutable de Windows: configurador, --run, --watch o --selftest."""
import sys

import backend

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--apply":
        sys.exit(backend.apply_update(sys.argv[2], int(sys.argv[3]), "--no-start" not in sys.argv))
    elif mode == "--stop":
        backend.stop_all()
    elif mode == "--start":
        backend.start()
    elif mode == "--uninstall":
        backend.uninstall()
    elif mode == "--watch":
        backend.watch()  # sin cargar Qt: apenas consume
    elif mode == "--run":
        if backend.single_instance("run"):
            log = open(backend.runtime_dir() / "log.txt", "w", encoding="utf-8", buffering=1)
            sys.stdout = sys.stderr = log
            import app
            sys.argv = sys.argv[:1]
            app.main()
    elif mode == "--selftest":
        import selftest
        sys.exit(selftest.run(sys.argv[2]))
    else:
        if backend.single_instance("configure"):
            import configure
            configure.main()
