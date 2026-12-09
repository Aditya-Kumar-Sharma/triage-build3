# The bank's support queues

Every message that reaches the support inbox should end up in exactly one of the seven queues below, or with a person. The queues are listed in the bank's own order: fraud first because it is the most urgent, then by how many messages each queue receives.

The example messages on this page were written for this document. They show the kind of message each queue receives; they are not taken from any dataset.

| Queue | What belongs here | Two example messages |
|---|---|---|
| FRAUD | A lost or stolen card or phone, a card that may be compromised, and card payments, cash withdrawals or direct debits the customer does not recognise. The fraud desk freezes cards within minutes. | "My bag was stolen at the station and my travel card was inside, please block it now." / "There is a payment of 230 euros at a shop in Lisbon that I never made." |
| CARDS | Card delivery, activation, PIN, a card that does not work, virtual and disposable cards, Apple Pay or Google Pay, card limits and which cards are supported | "My new card came today but the app will not let me switch it on." / "Can I keep a virtual card just for online shopping?" |
| CHARGES | Fees and charges, refunds, card payments that are pending or reverted, exchange rates, being charged twice, and extra charges on a statement | "Why did I pay a fee when I bought something in dollars?" / "The hotel promised a refund ten days ago and I still cannot see it." |
| TRANSFERS | Sending and receiving money, beneficiaries, transfers that failed, are pending or were cancelled, and a balance that did not change after a transfer | "I sent money to my brother yesterday and he says nothing has reached him." / "How do I add my landlord as a new payee?" |
| TOPUPS | Topping up the card or account by card, bank transfer, cash or cheque, top-up limits, top-ups that failed or were reversed | "I loaded 5,000 rupees from my savings account but the card balance has not moved." / "What is the most I can add to the card in one day?" |
| ACCOUNT | Identity verification, source of funds, personal details, the passcode, closing the account, and who is eligible by age or country | "The app keeps asking me to prove who I am again." / "We shifted to Pune last month. How do I update where I live in the app?" |
| CASH | ATMs, cash withdrawals that are pending or declined, the wrong amount of cash, a card kept by the machine | "The machine in Bangkok gave me less money than I asked for." / "My card got stuck in the cash machine and never came out." |

## The two labels that are not queues

| Label | Where it appears | Meaning | Two example messages |
|---|---|---|---|
| HUMAN | In your predictions only | Your system hands the message to a person instead of choosing a queue. It costs Rs 12 per message under the bank's cost model (invented for teaching). | "Hi, anyone there? Something is wrong and I don't know who to ask." / "I need help with something, please call me back." |
| OUT_OF_SCOPE | In the gold labels only | The message is not a banking request, for example chit-chat or a question about another service. Auto-routing it to any queue counts as a misroute. | "Can you suggest a good place for dinner near the office?" / "Will it rain in Goa this weekend?" |

## Rules the bank applies

1. Scoring always uses the official map in `intent_to_queue.csv`, even when your team disagrees with it. Disagreements go in a change request (see `client/README.md`).
2. A fraud message must never wait in a non-fraud queue. Sending a fraud message to a person is safe; sending it to CARDS or CHARGES is not.
3. When you label field sample B and a message fits more than one queue, label the queue that must act first. A message that reports a possible fraud is labelled FRAUD, whatever else it asks.
