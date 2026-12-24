<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Ten-minute walkthrough

Look around a finished assessment before you start your own. You need a web browser and
nothing else.

The example is a made-up customer support assistant: a chatbot that answers questions
from a company's help articles and can look up a customer's orders.

## 1. Get the two files (1 minute)

Download both. On GitHub, open each link and choose **Download raw file**.

- The portal: [`aisvs-portal-v1.01.html`](../portal/aisvs-portal-v1.01.html)
- The example assessment:
  [`aisvs-assessment.yml`](../examples/customer-support-assistant/aisvs-assessment.yml)

## 2. Open the portal and load the example (1 minute)

1. Double-click `aisvs-portal-v1.01.html`. It opens in your browser.
2. Choose **Import files** and pick the `aisvs-assessment.yml` you downloaded.

The application appears in the table:

| Level | Coverage | Verified | Gaps | Failed |
| :---: | :---: | :---: | :---: | :---: |
| 2 | 48% | 70 of 145 | 75 | 3 |

## 3. Read the scorecard (2 minutes)

Select the application's name to open its scorecard.

![The scorecard for the example: 48% coverage, 70 of 145 verified, 75 gaps, 3 failed](images/portal-scorecard.png)

What the numbers mean:

- **145 applicable.** At Level 2 the team has 172 requirements in scope. They marked 27
  as not applicable, each with a reason. That leaves 145.
- **70 verified.** For 70 of them the team linked evidence.
- **48% coverage.** 70 divided by 145.
- **75 gaps.** Everything applicable that is not yet verified: 3 failed, 5 partly done
  and 67 not looked at yet.

Under **Checks**, the portal warns that five failed or partly done requirements have no
ticket and no plan. That is the kind of thing the toolkit catches for you.

## 4. See what was left out, and why (1 minute)

Open the **2. Scope** tab. Chapter C1, about training data, is out of scope with the
reason that the team does not train or fine-tune models. A chapter taken out without a
reason would still count.

## 5. Look at one requirement (2 minutes)

1. Open the **3. Assess** tab.
2. Set the **Status** filter to **Failed**.
3. Find **C5.2.2**. The grey box is the requirement, word for word from OWASP.
4. Select **Guidance from AISVS Toolkit** underneath. It explains what to build, why it
   matters, how to test it and what evidence to keep.

![A requirement with its OWASP text and the toolkit's guidance opened](images/portal-assess.png)

The team's note says the assistant does not yet filter documents by what the person
asking is allowed to see. That is a real gap, recorded honestly.

## 6. Change something (2 minutes)

1. Still on **3. Assess**, set the filter to **Not assessed** and pick any requirement.
2. Set its status to **Verified**. The portal tells you to add evidence, and the count
   at the top does not change.
3. Type something in **Evidence**, for example `tests/test_example.py`. Now the count
   goes up by one.

That is the main rule of the toolkit: no evidence, no credit.

## 7. Take your work with you (1 minute)

Open the **Export** tab and choose **Download aisvs-assessment.yml**. That one file
holds the whole assessment. You can import it into the portal on another computer, keep
it in your code repository, or turn it into a spreadsheet.

## Now do your own

Go back to **Applications**, choose **New application** and follow the four numbered
tabs. The [start here guide](start-here.md) lists the steps, and the
[portal guide](portal.md) covers the details.

To remove the example, choose **Delete** next to it in the table.
