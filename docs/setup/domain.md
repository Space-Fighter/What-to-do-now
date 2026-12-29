# DayGoof server: on my PC, with my own domain

Like the PC version, but with your own address and without Tailscale.

The pictures are simplified drawings, so the real pages can look a little different.

## 1. Install Docker Desktop

It runs the server on your PC. Install it, open it and wait until it says Engine running.

**[Open the page](https://www.docker.com/products/docker-desktop/)**

![Install Docker Desktop](../../app/assets/guides/docker.gif)

## 2. Download DayGoof

On GitHub, press Code, then Download ZIP. Unpack the file.

**[Open the page](https://github.com/Space-Fighter/What-to-do-now/tree/main-qs4tsk)**

![Download DayGoof](../../app/assets/guides/download-code.gif)

## 3. Get your Claude key

With Claude Code installed, run the command below in a terminal and sign in. Copy the key that starts with sk-ant-oat01.

    claude setup-token

![Get your Claude key](../../app/assets/guides/claude-key.gif)

## 4. Make a tunnel

In Cloudflare, open Networking, then Tunnels, and create a tunnel called daygoof. Choose Docker and copy only the long text after --token. Your domain must be at Cloudflare.

**[Open the page](https://dash.cloudflare.com)**

![Make a tunnel](../../app/assets/guides/tunnel.gif)

## 5. Give it your domain

In the tunnel, add a published application. The hostname is your domain, and the service is the text below.

    http://server:8000

![Give it your domain](../../app/assets/guides/hostname.gif)

## 6. Start the server

Open a terminal in the folder server and run the command below, with your name and your domain. It needs Python. Paste the two keys when it asks.

    python setup_pc.py "Sam" Asia/Kolkata daygoof.com

![Start the server](../../app/assets/guides/run-setup.gif)

## 7. Scan the code with this phone

The PC shows a code at the end. Open the camera, point it at the code and tap the link.

![Scan the code with this phone](../../app/assets/guides/scan-code.gif)
