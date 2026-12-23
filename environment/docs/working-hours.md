# Working hours

Larkline only sends inside a campaign's working hours.

- Default: Monday to Friday, 09:00 to 17:00.
- Set them in Campaign > Settings > Working hours: days, start, end and **timezone**.
- The timezone is the **campaign's own setting**. It is not your browser's timezone and not each lead's timezone.
  A campaign set to `America/Los_Angeles` starts sending at 17:00 London time.
- A window cannot cross midnight: the end time must be after the start time.
- Steps that are due outside the window wait for the next window.

**Sending in each lead's own timezone** is not available. To reach several regions at local office hours, split your
leads by region into separate campaigns, each with its own timezone.
