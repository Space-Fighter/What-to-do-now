# DayGoof server: on my PC

Free and private. Works while the PC is on.

The pictures are simplified drawings, so the real pages can look a little different.

## 1. Install Docker Desktop

It runs the server on your PC. Install it, open it and wait until it says Engine running.

**[Open the page](https://www.docker.com/products/docker-desktop/)**

![Install Docker Desktop](../../app/assets/guides/docker.gif)

## 2. Connect PC and phone

Install Tailscale on both and sign in with the same account. Only your own devices can then reach the PC.

**[Open the page](https://tailscale.com/download)**

![Connect PC and phone](../../app/assets/guides/tailscale.gif)

## 3. Download DayGoof

On GitHub, press Code, then Download ZIP. Unpack the file.

**[Open the page](https://github.com/Space-Fighter/What-to-do-now/tree/main-qs4tsk)**

![Download DayGoof](../../app/assets/guides/download-code.gif)

## 4. Get your Claude key

With Claude Code installed, run the command below in a terminal and sign in. Copy the key that starts with sk-ant-oat01.

    claude setup-token

![Get your Claude key](../../app/assets/guides/claude-key.gif)

## 5. Start the server

Open a terminal in the folder server and run the command below, with your name. It needs Python. Paste the Claude key when it asks.

    python setup_pc.py "Sam" Asia/Kolkata

![Start the server](../../app/assets/guides/run-setup.gif)

## 6. Scan the code with this phone

The PC shows a code at the end. Open the camera, point it at the code and tap the link.

![Scan the code with this phone](../../app/assets/guides/scan-code.gif)
