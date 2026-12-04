# AI collaboration log

I used ChatGPT/Codex to generate the initial Flask/JSON application and to assist with later implementation, testing, and documentation. My role included defining the booking requirements and requesting corrections to the proposed workflows. These four examples summarize those exchanges; the prompts are paraphrased.

| Example | My request | AI output | My feedback and the resulting improvement |
| --- | --- | --- | --- |
| 1. Working application | Build a working booking application that I can run and explain for the milestone. | An initial Flask application with public booking, an owner dashboard, authentication, JSON storage, HTML/CSS/JavaScript, and run instructions. | The initial version provided the booking workflow. I then requested the changes below to make it better suited to photographers working at client events. |
| 2. Clearer site wording | Remove references to the website and sample event being a demo, including the privacy-page wording. | Revised product-facing text and a privacy page focused on how booking information is handled. | I wanted the site to read like a usable booking service. This was a wording improvement; the explanation of privacy and data handling remained useful. |
| 3. Booking details and flexible venues | Add a comments field and let clients choose a location, with travel included in Greater Montréal and a per-kilometre charge outside it. | Private booking comments, fixed/client venue modes, and a travel-pricing and review workflow. | A fixed venue did not cover photographers attending client events. I requested optional instructions and flexible addresses. The first travel version still asked clients to enter distance, which led to my next correction. |
| 4. Automatic travel distance | Calculate distance from the client's address and the photographer's Montréal starting address; update the price automatically and change only the necessary files. | Photon address lookup, OSRM road routing, automatic price updates, and server-verified signed quotes. | I rejected the manual kilometre field because clients should not have to calculate the distance themselves. The revised form uses the resolved address and road distance; failed lookups display an error and do not produce a guessed price. |

## Verification and preparation

The AI-assisted checks and their limits are recorded in [VERIFICATION.md](docs/VERIFICATION.md). They include server tests, rendered HTML checks, DOM assertions, a local HTTP booking flow, and December 3 checks of the free hosted application, including automatic pricing and persistence after a restart. AI also configured the free deployment after I created the hosting account.

Before my defense, I still need to rehearse the application on my presentation computer and practise explaining and changing the booking, authorization, and travel-pricing code. Free hosting is available for the optional deployment bonus. I will record my own rehearsal results after completing them.

## Follow-up: booking email

After the `final` release was published, I asked for confirmations to be emailed to clients and clarified that they should come from the photographer's email. AI assisted with the SMTP implementation, private sender setup script, booking/review notifications, delivery-status messages, owner-only resending and automated tests. The original application did not have an email sender. A real photographer email and provider authorization are required before claiming live delivery; a fictional test address is insufficient. The frozen release/report describe the earlier version.

I completed private sender authorization. An AI-assisted check then submitted a booking through the live form and verified the resulting confirmation in the destination mailbox. The live result and automated-test limits are recorded in `docs/VERIFICATION.md`.
