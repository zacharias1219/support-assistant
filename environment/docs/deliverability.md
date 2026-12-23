# Deliverability basics

1. **Authenticate your domain**: SPF, DKIM and DMARC records for every sending domain.
2. **Warm up new mailboxes**: about 30 emails a day for the first 2 weeks, then raise slowly. Hard cap is 200 a day.
3. **Turn off open tracking for first cold emails.** It is on by default; the tracking pixel can hurt inbox placement.
4. **Use a custom tracking domain**: add a CNAME from e.g. `track.yourdomain.example` to `track.larkline.example`,
   then set it in Settings > Deliverability.
5. **Keep lists clean**: campaigns pause automatically when more than 8% of the last 100 emails bounce.
6. Write like a person: plain text, few links, no attachments in step 1.
