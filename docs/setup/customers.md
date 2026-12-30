# Opening DayGoof for customers

**Our server:** `https://daygoof.com`, on Oracle. There the keys go into the file `server/.env`. After a change: `docker compose up -d` in the folder `server`.
**Our two apps:** `downloads/DayGoof.apk` is for customers. `downloads/DayGoof-testing.apk` is for us (`"testing": true` in `app/frontend-controls.json`): it also has the test ring and "I run my own server".

Steps 1 to 4 are enough to begin. The app shows only the buttons that are set up.
Every key goes into the server's settings (Render: your service, then **Environment**). Never put a key into the app, into GitHub or into a chat.

| | What for | Cost |
|---|---|---|
| 1. A server | One address for all customers | Free to begin with |
| 2. The thinking | Free on the customer's phone. Gemini for those who pay | Free, or by use with a limit you choose |
| 3. Google | "Continue with Google" | Free |
| 4. The app | Knows the address of the server | Free |
| 5. Email | "Send me a code" | Free for a small number. It needs your own domain |
| 6. Apple | "Continue with Apple" and the App Store | $99 a year |

## 1. The server

Follow [online.md](online.md). At the end you have an address such as `https://daygoof.onrender.com`. Below it is called `ADDRESS`.
When Render asks for `CLAUDE_CODE_OAUTH_TOKEN`, leave it empty: that is your own subscription, and customers may not use it.

## 2. The thinking

**Free version:** nothing to set up. The customer's phone loads an AI model once and thinks by itself.

**Paid version: Gemini.**

1. Open https://aistudio.google.com/apikey and make a key.
2. Turn on billing for its project. Only then do Google's terms for paid use count for your customers' data.
3. In the server's settings: `GEMINI_API_KEY` = the key.
4. Check the two limits: `DAILY_DOLLARS_EACH` (0.15 = 15 cents for one customer on one day) and `MONTHLY_DOLLARS` (20 = all customers together). After the daily limit the phone's own model goes on.
5. Turn it on for a customer: `docker compose run --rm -T server python -m src.plus someone@example.com on`. The app can't take payments yet.

Leave `ANTHROPIC_API_KEY` empty. With it, Claude's paid API would answer every customer, also those who don't pay.

## 3. Google

1. Open https://console.cloud.google.com and make a new project, "DayGoof".
2. Open **Google Auth Platform** and fill in the name of the app, your email address, and the audience **External**.
3. Under **Clients**, create a client of the kind **Web application**. (Not Android and not iOS: our server does the sign-in.)
4. Under **Authorized redirect URIs** add exactly `ADDRESS/v1/auth/google/callback`.
5. In the server's settings: `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`.
6. Under **Audience**, press **Publish app**. Before that, only the test users you list there can sign in.

## 4. The app

1. In `app/frontend-controls.json` write `"server": "ADDRESS"`.
2. Build the app again (see [app/README.md](../../app/README.md)).

## 5. Email

1. You need a domain of your own. [domain.md](domain.md) explains that.
2. Open https://resend.com, add the domain under **Domains**, and copy the lines it shows into your domain's DNS settings.
3. Make an API key that may only send.
4. In the server's settings: `RESEND_API_KEY` = the key, `EMAIL_FROM` = `DayGoof <hello@your-domain>`.

## 6. Apple

The App Store asks for this if an app also offers Google.

1. Join the Apple Developer Program at https://developer.apple.com.
2. Under **Identifiers**, make an **App ID** `app.daygoof` with **Sign in with Apple**.
3. Make a **Services ID**, for example `app.daygoof.signin`. Switch on **Sign in with Apple**, and add your domain and the return address `ADDRESS/v1/auth/apple/callback`.
4. Under **Keys**, make a key for **Sign in with Apple** and download the file. That works only once.
5. In the server's settings: `APPLE_CLIENT_ID` (the Services ID), `APPLE_TEAM_ID`, `APPLE_KEY_ID`, and `APPLE_PRIVATE_KEY` (the whole text of the file).
6. So that hidden addresses get your emails, add your sender under **Sign in with Apple for Email Communication**.

## Is it ready?

- `ADDRESS/v1/auth/ways` shows `true` for each way that is set up.
- Sign in on a phone, make a plan, and look at **Settings, Account**: the bar moves a little.
- Before the app goes into a store, it needs a page about privacy. Google Play also wants a web page where people can ask to delete their account.
