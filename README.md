# Roy 🐈‍⬛

A little grey pixel cat who lives on your desktop.

## In memory of Roy 🤍

I made this in loving memory of Roy, my beloved cat.
We were a family for 10 wonderful years, until Roy became ill and crossed the rainbow bridge.
May you rest peacefully, surrounded by happiness and love.
I miss you, Roy.

![Roy's poses](docs/roy-poses.png)

## Download

No Python needed. Pick your file from [**Releases**](https://github.com/jihoisworking/roy/releases).

### Windows

1. Download `Roy.exe` and double-click it.
2. The app is not code-signed, so Windows may say **Windows protected your PC**. Click **More info → Run anyway**. Some antivirus programs also flag apps packed this way by mistake.

### macOS (beta)

> The macOS version has only been checked by automated runs on GitHub's macOS machines. It has not been tried by a person on a real Mac, so transparency, dragging and the menu may misbehave. Please [open an issue](https://github.com/jihoisworking/roy/issues) if something looks wrong.

1. Download `Roy-macos-apple-silicon.zip` (M1 or later) or `Roy-macos-intel.zip`, and unzip it.
2. Open `Roy.app`. It is not notarized, so macOS blocks it the first time: go to **System Settings → Privacy & Security** and choose **Open Anyway**.

### Run from source

With [Python 3](https://www.python.org/downloads/) installed, download this repository and double-click `start.bat` (Windows) or `start.command` (macOS). No extra packages are required.

## Life with Roy

| You | Roy |
|---|---|
| Leave Roy alone | Mostly rests in one pose for a long while. Sits, wraps up in the tail, licks a paw and washes, yawns, stretches, and now and then takes a stroll |
| Wait 3 to 5 minutes | Curls up for a nap of a few minutes |
| Click | Closes both eyes and sends hearts |
| Drag | Dangles, then drops when you let go |
| Drop onto a window | Sits on its top edge, walks and naps there, and rides along when you move it |
| Now and then, by itself | Stares at a window above, wiggles, and leaps up |
| Right-click | Take a nap / Wake up, Size (Small / Medium / Large), Jump onto windows on or off, Send home (quit) |

## Good to know

- Roy stays on the taskbar or Dock edge and on window tops. With several monitors, drag Roy to move to another one.
- At the end of a window Roy turns back, or sometimes hops down. Closing, minimizing or covering the window makes Roy fall.
- Maximized windows cannot be climbed, and Roy does not try jumps that are too high or too far.
- On Windows, clicks pass through the empty space around Roy. On macOS they may not.
- Only the **positions** of other windows are read, never their contents.
- Nothing is sent over the internet. Only the chosen size and the jump setting are remembered, in small files in your home folder (`.roy_size`, `.roy_no_jump`; macOS also uses `.roy.lock`).
- Roy does not start automatically with your computer.

## Code

| File | What it does |
|---|---|
| `roy.py` | The see-through window and the mouse |
| `behavior.py` | What Roy does and when |
| `sprites.py` | The pixel art, drawn from simple shapes |
| `windows.py`, `macos.py` | Everything specific to each system |

```
python -m unittest test_behavior   # behavior tests
python smoke.py                    # start Roy and walk through every state
python preview.py docs/roy-poses.png
python make_icon.py build         # app icons
pyinstaller --onefile --windowed --name Roy --icon "%CD%\build\roy.ico" --specpath build roy.py   # Windows app
```

## License

[MIT](LICENSE)

---

Made by [jihoisworking](https://github.com/jihoisworking) · crib #4
