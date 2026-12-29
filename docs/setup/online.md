# DayGoof server: online, with Render

Free and always on. Your PC can be off.

The pictures are simplified drawings, so the real pages can look a little different.

## 1. Get your Claude key

On your PC, with Claude Code installed, run the command below in a terminal and sign in. Copy the key that starts with sk-ant-oat01.

    claude setup-token

![Get your Claude key](../../app/assets/guides/claude-key.gif)

## 2. Make a free database

Sign in to Neon, make a project called daygoof in Singapore, press Connect and copy the connection string.

**[Open the page](https://console.neon.tech)**

![Make a free database](../../app/assets/guides/neon.gif)

## 3. Start the server

Open this link and sign in to Render with GitHub. Paste the connection string and the Claude key, then press Deploy. The first start takes several minutes.

**[Open the page](https://render.com/deploy?repo=https://github.com/Space-Fighter/What-to-do-now/tree/main-qs4tsk)**

![Start the server](../../app/assets/guides/render-deploy.gif)

## 4. Show the code

In Render, open Environment and copy DEVICE_KEY. Then open your server’s address, paste the key and press Show the code.

![Show the code](../../app/assets/guides/device-key.gif)

## 5. Scan it with this phone

Open the camera, point it at the code and tap the link. DayGoof connects itself.

![Scan it with this phone](../../app/assets/guides/scan-code.gif)
