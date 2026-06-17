# Legal — StudyBot

This document complements `LICENSE` (GNU AGPLv3) with the jurisdiction
anchor, the commercial-licensing channel, and a pointer to the
contributor agreement. It is **not** legal advice; it is the
maintainer's stated terms for using this software.

---

## 1. Default open-source license — AGPLv3

StudyBot is published under the [GNU Affero General Public License v3.0](./LICENSE).

What this means in practice:

- **You may** use, study, modify, and redistribute the software for any
  purpose, including commercial purposes, **provided that** any version
  you distribute or run as a network service is itself released under
  AGPLv3 and its complete corresponding source code is made available to
  every user of that service.
- **Running it privately** (no users beyond yourself) creates no
  obligation. The "network service" clause (AGPLv3 §13) applies the
  moment a third party interacts with the software over a network.
- **If you fork** and run a public-facing version of StudyBot
  (a SaaS, a hosted demo, an internal tool exposed to users), you must
  publish the source of *your modified version*, including every change
  you made.

If those terms do not suit your use case, see §3 below.

## 2. Jurisdiction and venue

To the extent permitted by law, any legal dispute arising from the use,
modification, or distribution of this software under AGPLv3 is governed
by the laws of the **Kingdom of Morocco**, and shall be resolved
exclusively before the competent courts of **Casablanca, Morocco**.

Each party expressly waives any right to argue *forum non conveniens* or
to seek transfer of venue.

If a clause of AGPLv3 is found unenforceable in the chosen venue, the
remaining provisions of AGPLv3 continue in full force; only the
specific unenforceable clause is severed.

> *Maintainer note: if you are reading this from a jurisdiction whose
> law renders any clause above unenforceable, you must still treat the
> rest of AGPLv3 and this addendum as binding. Continued use of the
> software signals acceptance of these terms.*

## 3. Commercial licensing — opt-out of AGPLv3

If you want to use, embed, modify, or redistribute StudyBot **without**
the AGPLv3 reciprocity requirement (e.g. inside a closed-source SaaS or
a proprietary product), you must obtain a separate **commercial
license** from the maintainer.

A commercial license is a private, signed agreement governed by
Moroccan law. It typically covers:

- Use of the current and future versions in proprietary products.
- Removal of the network-source-disclosure obligation of AGPLv3 §13.
- A defined liability cap and an arbitration clause in lieu of court.
- An indemnity for upstream open-source dependencies that StudyBot uses.

To request a commercial license, contact the maintainer at the email
listed on the [`@killpathic` GitHub profile](https://github.com/killpathic)
with the subject `StudyBot — Commercial License Inquiry`. Please
include: your legal entity name, country of incorporation, the intended
deployment (number of seats / users), and your timeline.

Open-source users do **not** need to contact the maintainer; AGPLv3
covers all permitted non-commercial and reciprocal-commercial use.

## 4. Contributor License Agreement (CLA)

Every external contribution to this repository requires a signed
**Contributor License Agreement**.

- The CLA grants the maintainer an irrevocable, worldwide, royalty-free
  copyright and patent license to the contribution.
- It allows the maintainer to **relicense** future versions of StudyBot
  (for example, to issue a commercial license under §3 above) without
  requiring re-permission from each contributor.
- It does **not** transfer copyright ownership: contributors retain
  authorship of their work.

The full CLA text lives in
[`.github/CONTRIBUTORS_AGREEMENT.md`](./.github/CONTRIBUTORS_AGREEMENT.md).
Signing is automated by the CLA Assistant workflow
(`.github/workflows/cla.yml`): when you open a pull request, the bot
posts a comment asking you to reply with the consent line. Your
signature is recorded against your GitHub identity and stored in the
maintainer-controlled `cla-signatures` artifact.

A pull request from an unsigned contributor **will not be merged**.

## 5. Corpus and third-party content

The AGPLv3 license applies only to the **code** in this repository and
to the two synthetic sample documents under `data/pdfs/_sample/` (which
are original works authored by the maintainer).

It does **not** apply to any third-party documents (lesson PDFs, DOCX,
images) that a user places under `data/pdfs/` to run StudyBot against
their own corpus. Such content remains the property of its respective
copyright holders. Distributing StudyBot together with third-party
copyrighted content without separate authorisation is your
responsibility, not the maintainer's.

## 6. Trademarks

"StudyBot" is the working name of this project. The maintainer reserves
the right to register the name as a trademark in Morocco. No trademark
license is granted by AGPLv3; using the name "StudyBot" to describe a
modified fork in a way that suggests official endorsement is not
permitted.

## 7. Disclaimer

This software is provided "AS IS" without warranty of any kind, as
stated in AGPLv3 §15 and §16. The maintainer is a student running a
school MLOps project; do not deploy this to handle real student data
without an independent security review.

---

*Last updated: 2026-06-17. Future revisions of this file are tracked
through normal git history.*
