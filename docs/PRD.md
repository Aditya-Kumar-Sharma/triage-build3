TEMPLATE: delete this line when you fill this file.

# Product requirements: support inbox triage for the bank

One page when filled. Cut words, never sections. Each section follows a letter of TRIAGE, the framework to think from the brief (our construction). Replace every line in angle brackets.

| Owner | Reviewed by | Version and date | Pull request |
|---|---|---|---|
| <Product and Field Owner> | <two teammates> | <v1, Mon 7 Dec> | <#n> |

## T: Task. The problem in the client's money

<Two or three sentences. What does the inbox cost the bank today, who pays that cost, and what decision does your system take on every message? Use the bank's cost model from the brief, and say which figures are invented for teaching.>

**Users and their journey.** <Name every person who touches a message: the customer, the triage agent, the queue agents, the fraud desk, the operations lead. Draw one message's journey with its decision points. A Mermaid flowchart renders on GitHub; replace the placeholders.>

```mermaid
flowchart LR
  A[<arrives>] --> B{<first decision>}
  B -- <yes> --> C[<who acts>]
  B -- <no> --> D{<next decision>}
```

## R: Risk. What each wrong call costs

| Wrong call | Who is hurt, and how | Cost in the client's model | Cost the model leaves out |
|---|---|---|---|
| <a fraud message routed to a non-fraud queue> | | | |
| <a misroute between two ordinary queues> | | | |
| <an out-of-scope message auto-routed> | | | |
| <a clear banking message handed to a person> | | | |

## I: Inputs. What you have and what you lack

<Three bullets from docs/DATA_AUDIT.md: what the data is and where it comes from, its biggest weakness for an Indian bank, and how field sample B will test that weakness.>

## Scope and non-goals

- In scope: <...>
- Not in scope this week: <at least two things someone will ask for, written down now>

## Success measures linked to the client terms

| Client term | How we measure it | Our target on validation, with margin | Evidence file |
|---|---|---|---|
| Fraud messages auto-routed to a wrong queue | `client/accept.py` | <...> | `results/val/...json` |
| Out-of-scope messages auto-routed | | | |
| Misroutes among auto-routed messages | | | |
| Messages auto-routed | | | |
| Cost per 1,000 messages | | | |

<One sentence: why your validation target is stricter than the client's limit.>

## A: Alternatives. Eliminated one at a time, with a number

| Option | What it is | Evidence for | Evidence against | The deciding number | Verdict and date |
|---|---|---|---|---|---|
| <option 1> | | | | | <kept or eliminated, date> |
| <option 2> | | | | | |
| <option 3> | | | | | |

## G: Guardrails. When the system refuses and hands over

<List each condition under which a message goes to a person, and the test that proves the rule fires. Include empty input and a message that is not about banking.>

## E: Evidence that would change the decision

<Write two or three kill criteria before you see results: results that would make you refuse to ship, each tied to a client term and the data set it is measured on.>

## Risks to the project this week

| Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|
| | | | | |
