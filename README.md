# MiTransfer 0.1.3

[Русский](README.ru.md) · [English instructions](Instructions.en.txt) · [Build from source](#run-and-build-from-source)

MiTransfer copies text notes from Xiaomi Cloud to Samsung Notes over USB. This Windows preview targets the Xiaomi Mi 10 running MIUI Global 12.0.7 and the Galaxy S25. The app and extension each have a Russian / English selector at the top right.

**Tested on Xiaomi Mi 10 → Samsung Galaxy S25.** All 250 text notes transferred successfully in a real-world test.

> **Other phone models have not been tested. Use MiTransfer on other devices at your own risk.** Back up your notes and try one note before transferring the rest.

1. Load the Xiaomi folder as an unpacked Chrome or Edge extension. Open Notes in [Xiaomi Cloud](https://i.mi.com/) and open the extension. Click **Export JSON**.
2. Compare the export count with your phone. Keep the unencrypted JSON backup outside the repository.
3. Connect the Samsung phone with USB debugging enabled. Install [Android Platform-Tools](https://developer.android.com/tools/releases/platform-tools).
4. Open All notes in Samsung Notes. Transfer one note and verify that it was saved and remains editable before sending the rest.

## Changes in 0.1.3

On first use, the desktop app checks your Windows display language and the extension checks your browser’s interface language. Each selects Russian for Russian locales and English for all other or unknown locales. Both save the result independently. A saved preference takes priority on later launches and updates. You can change either language in the top right. Changing the language keeps your notes and progress intact. During a phone transfer the desktop selector is disabled. To change the export status language, reopen the extension and switch languages without starting another export.

## Note formatting

The converter preserves email addresses in angle brackets, comparisons and blank lines. It converts supported lists and checkboxes to text markers. For HTML examples, use the raw import button to preserve literal tags throughout the file. Check the preview before transferring.

## Limitations

The cloud interface and Samsung Notes screens may change. Returning to the list does not prove that the full text was saved. Keep the originals until you finish checking the transfer.

## Run and build from source

Use Python 3.11 with Tk. Put platform-tools beside transfer.py or add adb to PATH. The extension tests use Node.js 22. From the repository root, run

~~~powershell
python -m unittest -v
node --test test_extension.js
python transfer.py
~~~

To build on Windows, install PyInstaller 6.22.3 in a separate Python environment and run

~~~powershell
python -m PyInstaller --onefile --windowed --name MiTransfer transfer.py
~~~

The executable appears in `dist`. The browser extension is in the `Xiaomi` folder.
