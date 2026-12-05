# COPY PACK — Apna Kiryana frontend (PROPOSAL, awaiting Wadi's approval)

Status: proposed copy only. Nothing here ships until Wadi approves
it, per his standing rule for visible site copy. English only.
No emojis. No em dashes. Written for the shop theme: the visitor
scrolls from the street, through the door, and into the store.

---

## 1. Landing headlines (pick one)

**Option A**
"Your neighbourhood shop, now on WhatsApp."
Sub-line: "Order by text, voice note, or a photo of your list. Apna Kiryana reads it, checks the shelf, and confirms your order."

**Option B**
"Step inside Apna Kiryana."
Sub-line: "Scroll in, place your order in your own words, and watch it move from the counter to your door."

**Option C**
"The kiryana counter, in your pocket."
Sub-line: "Send your list the way you always have. We turn it into a confirmed order with live stock and honest prices."

Scroll hint (under the hero): "Scroll to step inside"
Door moment line (as the camera passes the door): "Welcome in."
Interior headline: "Step inside. You order, we handle the rest."

## 2. Section lines (landing, inside the shop)

- Shelves section heading: "Everything on the shelf, priced for today"
  Line: "Live stock and daily prices, checked before your order is confirmed. Nothing is promised that is not on the shelf."
- How it works heading: "From message to confirmed order"
  Steps:
  1. "Send it your way" / "Type it, say it, or photograph your handwritten list."
  2. "We read and check" / "Items, quantities, and units are read carefully, then matched against stock, price, and your usual brands."
  3. "You confirm" / "If anything is unclear or a price would change, you get one clear question. Never a guess with your money."
- Memory section heading: "The shop remembers you"
  Line: "Your usual rice, your regular milk, your credit balance. Ask for the usual and it is ready, after your confirmation."
- Safety section heading: "Careful with every order"
  Line: "Unusual quantities, duplicate messages, and large credit requests are flagged for the owner before anything is confirmed."
- Owner section heading: "Owners stay in control"
  Line: "A live board of every order, a queue of decisions that need you, and one tap to approve or correct."
- Closing line (before the footer): "Ready when you are. Send the first message."

## 3. Customer chat

Empty state (before the first message):
Heading: "What would you like to order?"
Line: "Type your list, record a voice note, or attach a photo of a handwritten list. Urdu, English, and Roman Urdu all work here."
Try-one chips (tappable examples):
- "2 kg chawal, dedh dozen anday"
- "The usual, please"
- "One pack of milk and 1 kg sugar"

Input hints:
- Text field placeholder: "Type your order..."
- Voice button label: "Hold to record a voice note"
- Photo button label: "Photo of your list"
- Send button label: "Send"
- Under-input microcopy: "One clear question at a time. We never guess on prices."

System replies (short forms the engine already produces, for UI framing):
- Confirmation header: "Order confirmed"
- Substitute prompt header: "One item is out of stock"
- Clarification header: "One quick question"
- Invoice link label: "View invoice"

## 4. Owner dashboard labels

Page title: "Owner Dashboard"
Subtitle: "Live orders, stock, and decisions for Apna Kiryana."

Stat strip:
- "Sales today"
- "Orders today"
- "Credit outstanding"
- "Low stock"

Order board columns:
- "New"
- "Needs clarification"
- "Packed"
- "Delivered"

WhatsApp status labels (for messages arriving from WhatsApp):
- **Accepted** — "The order passed every check and is confirmed."
- **Rejected** — "The message could not become an order, and the reason is recorded."
- **Needs reply** — "The customer was asked one clear question and we are waiting for the answer."
- **Owner decision** — "This one needs you. Approve, correct, or reject it from the queue."

Decision queue:
- Heading: "Needs your decision"
- Empty line: "Nothing is waiting. The shop is running itself."
- Buttons: "Approve" / "Correct" / "Reject"

Stock:
- Heading: "Stock and low-stock alerts"
- Low-stock badge: "Running low"
- Out-of-stock badge: "Out of stock"

Daily summary:
- Heading: "Today at the shop"
- Export buttons: "Download invoice (PDF)" / "Download sales and credit ledger"

Trace view:
- Heading: "How this message was handled"
- Line: "Every step, the extracted order, the checks, and the flags, in order."

## 5. Login and signup microcopy

Login page:
- Heading: "Welcome back"
- Line: "Sign in to run your shop."
- Phone field label: "Phone number"
- Password field label: "Password"
- Button: "Sign in"
- Demo hint chip: "Demo shop: 0300 1234567 / kiryana123"
- Switch line: "New to Apna Kiryana? Create your shop"

Signup page:
- Heading: "Register your shop"
- Line: "Two minutes, and your counter is open."
- Fields: "Shop name" / "Your name" / "Phone number" / "City" / "Create a password"
- Button: "Create my shop"
- Switch line: "Already registered? Sign in"
- Under-button microcopy: "Your customers, stock, and credit records stay private to your shop."

Auth errors (plain, no blame):
- Wrong credentials: "That phone number and password do not match. Please try again."
- Missing field: "Please fill in every field so we can open your shop."
- Session expired: "You were signed out. Please sign in again."

## 6. 404 line

Heading: "This aisle does not exist."
Line: "The page you are looking for is not on any shelf here."
Button: "Back to the shop"

## 7. Footer line

"Apna Kiryana. Kiryana and wholesale, run from one dashboard."
Small print: "Built by Team AXIONS for HackSphere 2026, Round 2."

---

Notes for the Coordinator:
- Headline Option A matches the line already used in the 3D
  preview concept, so picking A keeps preview and build identical.
- All engine-facing strings (substitute offers, totals, invoices)
  stay generated by the engine; this pack only covers static UI
  wording and labels.
