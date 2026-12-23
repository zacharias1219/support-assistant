# Sequences

A sequence is the list of steps each lead goes through. Up to **12 steps**.

Step types: email, LinkedIn connection invite (with optional note), LinkedIn message, LinkedIn profile visit.
InMail is not supported.

## Delays

Each step after the first waits a number of **calendar days** after the previous step (minimum 1). When a step is due,
it still waits for the next working-hours window, so a step due on Saturday goes out Monday morning if weekends are off.

## Replies stop the sequence

A lead leaves the sequence when they reply by email or on LinkedIn. Replies are picked up every 5 minutes.

## A/B variants

Email steps can have variants (Step > Add variant). Larkline splits leads evenly between variants.

## Editing a running campaign

You can edit steps while a campaign runs. Changes apply to leads that have not reached that step yet.
