import os
import signal
import subprocess
import time
from pathlib import Path

PID_FILE = Path("/tmp/stress.pid")


def _read_pid():
    try:
        if PID_FILE.exists():
            return int(PID_FILE.read_text().strip())
    except Exception:
        pass
    return None


def _write_pid(pid: int):
    PID_FILE.write_text(str(pid))


def _remove_pid():
    try:
        PID_FILE.unlink()
    except FileNotFoundError:
        pass
    except Exception:
        pass


def _is_pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except Exception:
        return False


def stop_process():
    pid = _read_pid()

    if not pid:
        print("저장된 PID가 없었음.")
        return

    if not _is_pid_alive(pid):
        print(f"PID {pid} 는 이미 종료되어 있었음.")
        _remove_pid()
        return

    try:
        pgid = os.getpgid(pid)
        print(f"stop target pid={pid}, pgid={pgid}")

        # 먼저 정상 종료 시도
        os.killpg(pgid, signal.SIGTERM)

        # 최대 3초 대기
        for _ in range(30):
            time.sleep(0.1)
            if not _is_pid_alive(pid):
                print(f"PID {pid} 정상 종료했음.")
                _remove_pid()
                return

        # 아직 살아 있으면 강제 종료
        print(f"PID {pid} 가 아직 살아 있어 SIGKILL 수행함.")
        os.killpg(pgid, signal.SIGKILL)

        for _ in range(20):
            time.sleep(0.1)
            if not _is_pid_alive(pid):
                print(f"PID {pid} 강제 종료했음.")
                _remove_pid()
                return

        print(f"PID {pid} 종료 확인이 되지 않았음.")

    except ProcessLookupError:
        print("프로세스 또는 프로세스 그룹이 이미 사라졌음.")
        _remove_pid()
    except PermissionError as e:
        print(f"종료 권한이 없었음: {e}")
    except Exception as e:
        print(f"stop_process 오류: {e}")


def start_process(timeout=300):
    stop_process()

    command = ["stress", "--cpu", "2", "--timeout", str(timeout)]

    process = subprocess.Popen(
        command,
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    _write_pid(process.pid)
    print(f"stress 시작했음. pid={process.pid}")
