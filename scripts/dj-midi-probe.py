"""Read a MIDI input without sending commands to the DJ controller."""

import argparse
import json
import sys
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", help="Exact input name. Omit to list inputs.")
    parser.add_argument("--seconds", type=float, default=30)
    args = parser.parse_args()
    if not 0 < args.seconds <= 300:
        parser.error("--seconds must be greater than 0 and at most 300")

    try:
        import mido
    except ImportError:
        parser.exit(1, "Install the probe dependencies from scripts/dj-midi-probe-requirements.txt.\n")

    try:
        backend = mido.Backend("mido.backends.rtmidi")
        names = backend.get_input_names()
        if args.port is None:
            print(json.dumps(names))
            return 0
        if names.count(args.port) != 1:
            parser.error("Expected one exact input name. Run without --port to list inputs.")

        with backend.open_input(args.port) as input_port:
            started = time.monotonic_ns()
            deadline = started + int(args.seconds * 1_000_000_000)
            print("Listening. Keep Traktor open and operate the test controls.", file=sys.stderr)
            while time.monotonic_ns() < deadline:
                message = input_port.poll()
                if message is None:
                    time.sleep(0.002)
                    continue
                if message.type in {"control_change", "note_on", "note_off", "pitchwheel"}:
                    event = message.dict()
                    event.pop("time")
                    event["elapsed_ns"] = time.monotonic_ns() - started
                    print(json.dumps(event), flush=True)
    except KeyboardInterrupt:
        return 0
    except (ImportError, OSError, RuntimeError) as error:
        print(f"MIDI input unavailable: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
