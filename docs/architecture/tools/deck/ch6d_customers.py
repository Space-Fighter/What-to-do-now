from kinds import *

chapter(8, "ch-customers", "Customers", "How many people use one server: how they sign in without a password, how nobody sees another’s plan, how the AI is paid for, and how the costs stay small.")

slide("who-pays", "Idea: who pays for the thinking?", dia({
    "a": (0, 60, 820, 210, "**My own subscription**\nonly for my own messages\nthrough Claude Code in the runner\nno extra cost", "gray"),
    "b": (908, 60, 820, 210, "**The paid API**\nfor the messages of customers\nour server calls Claude directly\nI pay for each token", "green")},
    [], [(0, 330, 820, "**The rule:** Anthropic doesn’t permit an app to send its customers’ messages through a subscription. It also doesn’t permit an app to offer signing in with a Claude account."),
         (908, 330, 820, "**So customers need the API.** API means: a program talks to Claude directly, with a paid key. The key belongs to me and lies only on the server. Customers never see it."),
         (0, 560, 820, "**In our code:** if the setting ANTHROPIC_API_KEY is filled in, [[f-gateway|gateway.py]] uses [[f-claude|claude.py]]. If it is empty, it uses the runner, and nobody else can sign in."),
         (908, 560, 820, "**The server makes sure of it.** Without a paid key, room() refuses each customer, so my subscription can’t be used for them by mistake. A test checks this."),
         (0, 790, 1728, "**The new question:** each message now costs money, and I pay it. So this chapter also explains [[money|what a message costs]] and [[d-cost-guard|how it stays small]].")]),
    "The rule is in Anthropic’s documentation for Claude Code, on the page about legal and compliance.")

board = lambda sid, name, title, foot, notes: slide(sid, title, picture(name, 96, 134, 1728, 860, title), notes, foot)
board("d-customers", "customers", "Many customers on one page", "The key says who is calling. After that, only rows of this customer are read. Click a tag to see its code.",
      "Three devices, two customers, one server. Ana’s phone and tablet have different keys but the same account.")

slide("oauth", "Idea: let Google say who I am", dia({
    "c": (0, 60, 400, 130, "**Customer**\nwants to sign in", "blue"), "g": (664, 60, 400, 130, "**Google**\nknows the customer", "yellow"), "d": (1328, 60, 400, 130, "**DayGoof**\ntrusts Google", "teal")},
    [("c", "r", "g", "l", "“it’s me”"), ("g", "r", "d", "l", "“this is Sam”")],
    [(0, 250, 820, "**The problem with passwords:** people use the same one everywhere. If I stored passwords and lost them, I would harm my customers on other websites too."),
     (908, 250, 820, "**The idea:** I don’t check the person. Google does, as it does each day anyway, and gives me a signed note: “this is Sam, person number 1093847”."),
     (0, 470, 820, "**It is like a hotel** that accepts a passport. The hotel doesn’t know me, but it trusts the office that made the passport, and it can check that the passport is real."),
     (908, 470, 820, "**The names:** OAuth 2 is the rule book for the steps between the three. **OpenID Connect** adds the signed note about the person. Apple uses the same two."),
     (0, 700, 820, "**What Google tells us:** a number, a name and an email address. We ask for nothing else, so we can’t read mail or contacts."),
     (908, 700, 820, "**The cost:** a customer without Google or Apple needs [[email-code|another way]]. And if Google is down, nobody new can sign in. Phones that are signed in don’t notice, because they have their own key.")]),
    "Authentication means finding out who someone is. Authorisation means deciding what they may do.")
board("d-sign-in", "sequence-sign-in", "Signing in, step by step", "The next slides explain the secret (1), the fingerprint (2) and the signed note (8).",
      "Twelve steps, but I see only two: I tap the button, and I choose my Google account.")

slide("pkce", "Idea: a secret that proves it is the same phone", dia({
    "p": (0, 60, 400, 130, "**Phone**\nmakes a secret", "blue"), "s": (900, 60, 400, 130, "**Server**\nkeeps the fingerprint", "teal"),
    "t": (0, 300, 400, 110, "**A thief**\nhas only the code", "coral"), "s2": (900, 300, 400, 110, "**Server**\n“and the secret?”", "teal")},
    [("p", "r", "s", "l", "first: sha256(secret)\nlast: the secret itself"), ("t", "r", "s2", "l", "the stolen code", {"color": "coral"})],
    [(0, 470, 820, "**The problem:** at the end of the sign-in, a link with a code opens the app. Another app on the phone might claim the same link and catch the code."),
     (908, 470, 820, "**The solution:** before anything else, the phone makes a long random secret. It sends only the [[hashing|fingerprint]] of it. To collect the key, it must show the secret itself."),
     (0, 690, 820, "**Why a thief can’t do it:** the fingerprint travels openly, but nobody can turn it back into the secret. A code without the secret is worth nothing."),
     (908, 690, 820, "**The name is PKCE** (Proof Key for Code Exchange), spoken “pixy”. It is part of the modern rules for OAuth in apps, because an app can’t hide a password: everybody can take an app apart and look inside."),
     ]),
    "In our code: openProvider() makes both on the phone, and finish() compares them on the server.", "In our code: [[A24|openProvider()]] makes both on the phone, and [[S28|finish()]] compares them on the server.")

slide("jwt", "Idea: a signed note that anybody can check", cols(
    col(836, sec("The note, after opening it", [], "yellow", first=True), code([(1, '{ "iss": "https://accounts.google.com",'), (2, '  "aud": "our client id",'), (3, '  "sub": "1093847...",'), (4, '  "nonce": "kq83Zx...",'), (5, '  "exp": 1798600000,'), (6, '  "email": "sam@gmail.com",'), (None, '  "email_verified": true,'), (None, '  "name": "Sam" }')], 836),
        sec("What the numbers mean", ["**Who made it.** It must be Google.", "**For whom.** It must be DayGoof. A note made for another app is refused.", "**The person’s number.**", "**For which sign-in.** An old note is refused.", "**Until when** it is valid.", "**The address**, and if Google checked it."], "yellow", numbered=True)),
    col(836, sec("How can I know that Google wrote it?", "Google has two keys that belong together. With the **private key**, which only Google has, it signs the note. With the **public key**, which everybody may download, anybody can check the signature, but nobody can make one.", "green", first=True),
        sec("What if somebody changes one letter?", "The signature is calculated from the whole text. If one letter changes, it doesn’t fit any more, and we refuse the note.", "coral"),
        sec("The difference to a fingerprint", "A [[hashing|fingerprint]] shows that a text is unchanged. A signature also shows **who** it comes from.", "blue"),
        sec("The name", "**JWT**, a JSON Web Token: three parts with dots between them. The first says which key was used, the second is the note, the third is the signature. It isn’t secret, only protected against changes.", "yellow"))),
    "RS256 is the kind of signature that Google and Apple use here. We accept no other kind.")
file_slide("f-signin")
code_slide("S27")
params("p-jwt", "The function: jwt.decode()", "**The library:** PyJWT. It opens a signed note, checks all that we tell it to check, and raises an error if one thing is wrong.",
       'who = jwt.decode(statement, key.key, algorithms=["RS256"], audience=client,\n                 issuer=provider.issuers, leeway=30, options={"require": ["exp", "iat", "sub"]})',
       [["statement", "The signed note.", "A text with two dots in it."],
        ["key.key", "The provider’s public key. PyJWKClient downloads it and picks the right one.", "A key object."],
        ["algorithms", "Which kinds of signature we accept. Without this list, a thief could choose a weak one.", "A list. We allow only RS256."],
        ["audience", "The note must be made for this app.", "Our client id."],
        ["issuer", "The note must be made by one of these.", "A list of names."],
        ["leeway", "Two computers never have exactly the same time, so a small difference is fine.", "Seconds. We allow 30."],
        ["options", "These entries must be there. A note without an end would be valid forever.", "A dictionary."]])
code_slide("S35")
code_slide("S28")

slide("email-code", "Idea: six digits by email", dia({
    "a": (0, 40, 400, 120, "**I type my address**\nana@example.org", "blue"), "m": (664, 40, 400, 120, "**My mailbox**\n“042917 is your code”", "yellow"), "c": (1328, 40, 400, 120, "**I type the digits**\nand I am in", "green")},
    [("a", "r", "m", "l", ""), ("m", "r", "c", "l", "")],
    [(0, 210, 820, "**What it proves:** whoever can read the mail to this address owns it. That is enough to know who I am, without any password."),
     (908, 210, 820, "**Why digits and not a link?** I may read the mail on my PC. A link would open there, but I want to sign in on my phone. Digits can be typed anywhere."),
     (0, 420, 820, "**The maths:** there are 1,000,000 possible codes. A thief has 5 tries for each code. The chance is 5 / 1,000,000, which is 1 in 200,000."),
     (908, 420, 820, "**And with many codes?** An address gets five codes at first, then one every 12 minutes. That is about 125 codes a day with 5 tries each: 625 / 1,000,000, or 1 in 1,600 for a whole day of trying."),
     (0, 660, 820, "**The try is counted first**, and compared second. Otherwise a thief could send 1,000 guesses in the same moment, and all of them would see “no tries used yet”."),
     (908, 660, 820, "**The server says nothing about others.** It answers the same for a new address and for a customer’s. Otherwise anybody could find out who uses DayGoof.")]),
    "These numbers assume the thief also keeps asking for new codes. The owner of the address would see all of those emails.", "Another company, Resend, delivers the emails. Mail from an unknown server lands in the spam.")
code_slide("S30")

slide("linking", "Idea: when are two sign-ins the same person?", '<div class="cols">' + table([("Today I sign in with", 420, "yellow"), ("DayGoof already knows", 420, ""), ("What happens", 380, ""), ("Why", 508, "")], [
    ["Google, number 1093847", "Google’s number 1093847", "The same account", "The number never changes. This is the safest sign."],
    ["Apple, sam@gmail.com", "sam@gmail.com, from Google", "The same account", "Apple has checked this address."],
    ["A code to sam@gmail.com", "sam@gmail.com, from Google", "The same account", "I have just proved that I read this mailbox."],
    ["Google, boss@company.com", "boss@company.com, from a code", "**A new account**", "Google doesn’t run this mailbox. The Google account may belong to somebody who had the address years ago."],
    ["Apple, with a hidden address", "Nothing", "A new account", "Apple makes a secret address for people who want that."]], 1728) + "</div>"
    + dia({}, (), [(0, 0, 820, "**The danger** has a name: account takeover. If every address joined accounts, a stranger could make a Google account with an address that isn’t theirs any more, and would open the real owner’s plan."),
                   (908, 0, 820, "**Our rule:** an address joins two accounts only if the one who vouches for it also runs the mailbox. Google does that for gmail.com and for companies that use Google’s mail. trusted_email() in signin.py decides it.")], top=720),
    "Being too careful costs a customer a second account. Being too generous costs a customer their privacy. So we choose the first.")
code_slide("S29")
file_slide("f-accounts")

slide("isolation", "Idea: nobody sees another’s plan", dia({
    "k": (0, 60, 380, 130, "**The key**\nis the only proof", "blue"), "u": (560, 60, 420, 130, "**require_token()**\ngives a user_id", "teal"), "q": (1160, 60, 568, 130, "**Every question**\n... where user_id = this one", "orange")},
    [("k", "r", "u", "l", ""), ("u", "r", "q", "l", "")],
    [(0, 250, 820, "**The rule:** the customer’s id always comes from the key, never from the request. If the phone could say “I am Ana”, anybody could say it."),
     (908, 250, 820, "**The typical mistake** has a name: broken access control. A program checks that I am signed in, but forgets to check that task 17 is mine. So I could change the number and see yours."),
     (0, 470, 820, "**In our code:** a task is found by its id **and** its owner in one question. For a task of somebody else, the answer is the same as for a task that doesn’t exist."),
     (908, 470, 820, "**The AI has no choice either.** Its tools don’t have a field for the person. The server fills it in from the [[turn-key|key for this one message]], so no clever text can change it."),
     (0, 690, 820, "**How we test it:** two customers sign in. One gets a plan, facts and messages. Then every endpoint must show the other one exactly what an empty account sees."),
     (908, 690, 820, "**One more wall for later:** Postgres can check the owner of each row by itself. This is called row level security. It would still protect us if a question forgot the owner.")]),
    "This is one of the most common security problems on the web.")
slide("leaving", "Idea: leaving must be as easy as joining", dia({
    "b": (0, 60, 400, 120, "**Delete my account**\nin Settings", "coral"), "t": (560, 60, 560, 120, "**One transaction**\nall tables of this customer", "orange"), "p": (1280, 60, 448, 120, "**The phone**\nplan and alarms gone", "blue")},
    [("b", "r", "t", "l", ""), ("t", "r", "p", "l", "worked")],
    [(0, 240, 820, "**Why it must exist:** Apple and Google accept an app with accounts only if people can delete theirs inside the app. And it is fair: the plan belongs to the customer."),
     (908, 240, 820, "**The danger:** I add a new table next year and forget it here. Then something stays behind, and nobody notices."),
     (0, 460, 820, "**The solution:** the code has no list of tables. It asks SQLAlchemy for all of them and clears each one that has a user_id. A new table is included by itself."),
     (908, 460, 820, "**The test** fills every table for two customers and deletes one. All tables must be empty for the first and unchanged for the second. If a new table is missing in the test, the test fails too."),
     (0, 680, 820, "**Signing out is different.** It ends only the key of this phone. The plan stays on the server, and the phone forgets it."),
     (908, 680, 820, "**What can remain for a while:** the backups at Neon, until they get too old. A privacy page must say so.")]),
    "A soft delete, as for tasks, would be wrong here: deleted must mean deleted.")
code_slide("S36")

slide("hand-loop", "Idea: now we run the agent loop ourselves", dia({
    "s": (0, 60, 440, 150, "**claude.py**\nsends the talk so far\nand the list of tools", "teal"), "c": (1000, 60, 440, 150, "**Claude’s API**\nanswers once", "yellow"),
    "t": (0, 390, 440, 130, "**use()**\nruns the tool", "green"), "e": (1000, 390, 440, 130, "**end_turn**\nshow the answer", "blue")},
    [("s", "r:0.3", "c", "l:0.3", "the whole conversation"), ("c", "l:0.8", "s", "r:0.8", "tool_use: “please run add_tasks”", {"at": (460, 192), "w": 520, "dash": 1}), ("s", "b:0.3", "t", "t:0.3", ""), ("t", "t:0.7", "s", "b:0.7", "the result", {"at": (330, 285), "w": 170}), ("c", "b", "e", "t", "finished")],
    [(0, 550, 820, "**Claude’s API remembers nothing.** Each call sends the whole conversation again: my message, what Claude ordered, and what the tools said. That is the [[agent-loop|agent loop]], and now it is our own code."),
     (908, 550, 820, "**Why not Claude Code here, too?** It starts a program for every message, which needs memory and time. With an API key a direct call is smaller, and we can count each token."),
     (0, 755, 820, "**stop_reason says why Claude stopped.** `end_turn`: finished. `tool_use`: it wants a tool. Everything else, such as `max_tokens`, means the reply was cut off."),
     (908, 755, 820, "**The dangerous case:** a reply that was cut off can hold half an order. So we run tools only for `tool_use`, and in every other case the plan stays as it was.")]),
    "Both ways use the same tools and the same rules. Only the program that runs the loop is different.")
params("p-messages", "The function: client.messages.stream()", "**The library:** Anthropic’s own SDK for Python. This function makes one call to Claude, and gives us the answer bit by bit.",
       'async with client().messages.stream(\n    model=model, max_tokens=16_000, tools=tools, messages=talk, output_config={"effort": job.effort},\n    system=[{"type": "text", "text": job.system, "cache_control": KEEP}], cache_control=KEEP) as stream:',
       [["model", "Which model answers. [[router|choose()]] picks a small or a larger one.", "A name, such as claude-haiku-5-5."],
        ["max_tokens", "The most it may write in one reply, its thinking included.", "A number. 16,000 is enough for a whole week."],
        ["tools", "The tools it may ask for: name, description and shape of the input.", "A list. It is the same for every customer."],
        ["messages", "The conversation so far.", "A list, which grows in each round."],
        ["output_config", "effort says how much it should think before it answers.", "low, medium, high, xhigh or max."],
        ["system", "Our rules for the assistant. They never change.", "A list of texts."],
        ["cache_control", "“Remember everything up to here.” One mark is after our rules, one moves along with the talk.", "ephemeral: kept for five minutes."]])
file_slide("f-claude")
code_slide("S31")
code_slide("S32")

slide("money", "The maths: what does one message cost?", cols(
    col(836, sec("An example: one call to the small model", [], "yellow", first=True),
        table([("Tokens", 260, ""), ("How many", 190, ""), ("Price for a million", 206, ""), ("Cost", 180, "")], [
            ["new text", "1,000", "$0.10", "0.000100"], ["stored for later", "2,000", "$0.125", "0.000250"], ["remembered", "10,000", "$0.01", "0.000100"], ["written by Claude", "200", "$0.50", "0.000100"], ["**together**", "13,200", "", "**$0.000550**"]], 836),
        sec("One message needs about three calls", "3 × 0.00055 = $0.00165. For 15 cents a customer gets about **90 such messages a day**. For 20 dollars, all together get about **12,000 a month**.", "green"),
        sec("The larger model costs almost twenty times more", "The same call to Sonnet costs $0.01. So the [[router|router]] uses it only for planning a whole day.", "coral")),
    col(836, sec("Why remembered text matters so much", "Our rules and the 17 tools are long, and they are the same for every customer. Without the [[prompt-cache|cache]], the 13,000 tokens that Claude reads would all be new: 13,000 × 0.10 / 1,000,000 + 0.0001 = $0.0014. That is **two and a half times** as much.", "blue", first=True),
        sec("Why the tools are sorted", "The cache works only if the text is the same from the first letter on. If two tools changed places, everything after them would count as new.", "blue"),
        sec("Why we count in millionths", "One call costs 550 millionths of a dollar. Computers can’t store 0.1 exactly as a number with a comma, and many small errors add up. Whole numbers are always exact.", "yellow"),
        sec("Please note", "The token numbers are an example. The real ones are in the table usage as soon as customers use it. The prices are from December 2026.", "gray"))),
    "The prices come from Anthropic’s price list. PRICES in usage.py holds them.")
board("d-cost-guard", "cost-guard", "The limits that protect my money", "The two limits are settings: DAILY_DOLLARS_EACH and MONTHLY_DOLLARS.",
      "The cheapest question comes first. A customer without room can still use the buttons, the alarms and the shortcuts.")
slide("why-limits", "Three questions about the limits", cards([
    ("Why one for each customer?", "One person, or one broken phone, could send thousands of messages. The daily limit stops that person and nobody else.", "yellow"),
    ("Why one for all together?", "A thief can make many accounts, and each one gets 15 cents a day. Only the monthly limit makes sure that I never pay more than I decided.", "coral"),
    ("Can it go a little over?", "Yes. The price of a call is known only after it. So the last call can go past the limit, by a few cents at most. I accept that, because stopping in the middle of a sentence helps nobody.", "green"),
    ("What if a call breaks off?", "The tokens are paid anyway. So the cost is written down in every case, even if the phone or the network fails.", "blue"),
    ("What do customers see?", "A bar in Settings with a percentage. They don’t see dollars, because my price isn’t their problem.", "orange"),
    ("And a second guard", "At Anthropic I can also set a spending limit for the key itself. If our code had a mistake, that one would still hold.", "teal")]),
    "Two independent limits are better than one clever limit.")
file_slide("f-usage")
code_slide("S33")
code_slide("S34")

slide("signin-screens", "What the customer sees", photo("signin-screens", 96, 140, 1728, 800, "Signing in, typing the code, and the card Account in Settings"),
      "The sign-in page, the six digits, and the card Account.", "The real app code, drawn in a browser.")
file_slide("f-signin-app")
params("p-browser", "The function: openAuthSessionAsync()", "**The library:** expo-web-browser. It opens the phone’s own browser over the app, and closes it when the sign-in comes back.",
       "const result = await WebBrowser.openAuthSessionAsync(page, 'daygoof://signed-in');",
       [["page", "The address to open. Ours is /start on our server, which sends the browser on to Google.", "A web address."],
        ["'daygoof://signed-in'", "When the browser is sent to an address that begins like this, the sign-in is over.", "An address of our own app."],
        ["result.type", "How it ended.", "success, cancel or dismiss."],
        ["result.url", "The address that came back, with our code in it. Only the iPhone gives it to us here.", "daygoof://signed-in?code=..."]],
       "**Why not a small web page inside the app?** Then the app could read the password while I type it. Google refuses such pages. In the phone’s own browser the app sees nothing, and I am often signed in there already.")
code_slide("A24")
file_slide("f-account-card")
code_slide("A25")
