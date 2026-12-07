import path from "node:path";
import { expect, test } from "@playwright/test";

const SAMPLE_CV_PATH = path.resolve(__dirname, "../fixtures/sample_cv.pdf");

test.describe("FounderReach AI End-to-End Candidate Journey", () => {
  test("new user registers, uploads CV, reviews profile, discovers startup, inspects founder, drafts & test-sends email, tracks outreach, and checks live dashboard", async ({
    page,
  }) => {
    const uniqueEmail = `e2e_${Date.now()}@example.com`;

    // 1. Register
    await page.goto("/register");
    await page.getByLabel("Full name").fill("Krishna Sharma");
    await page.getByLabel("Email address").fill(uniqueEmail);
    await page.getByLabel("Password (min 8 chars)").fill("StrongPass123!");
    await page.getByRole("button", { name: "Create account" }).click();

    await expect(page).toHaveURL(/\/onboarding/);

    // 2. Upload sample CV on Onboarding
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(SAMPLE_CV_PATH);

    await expect(page.getByText(/Extracted via/i)).toBeVisible();
    await expect(page.getByPlaceholder("Python, FastAPI, PostgreSQL, TypeScript, React, Docker")).toHaveValue(
      /Python/i
    );

    // 3. Add preferences, review, and approve profile
    await page
      .getByPlaceholder("Backend Engineer, Full-Stack Engineer")
      .fill("Backend Engineer");
    await page
      .getByPlaceholder("AI, DevTools, SaaS, Fintech")
      .fill("DevTools, AI");
    await page
      .getByPlaceholder("Bengaluru, Mumbai, Remote")
      .fill("Bengaluru");

    await page.getByRole("button", { name: /Save & Approve Profile/i }).click();
    await expect(page.getByText(/Approved profile saved/i)).toBeVisible();

    // 4. Compute & discover startups
    await page.getByRole("button", { name: /Find Ranked Startups/i }).click();
    await expect(page).toHaveURL(/\/discover/);

    await page.getByPlaceholder("Search startup, founder, skill...").fill("SigNoz");
    await expect(page.getByText("Pranay Prateek")).toBeVisible();

    // Save founder
    await page.getByRole("button", { name: "Save founder" }).first().click();

    // 5. Open Founder Profile
    await page.getByRole("link", { name: "Pranay Prateek" }).first().click();
    await expect(page).toHaveURL(/\/founders\//);
    await expect(page.getByText("Publicly Listed")).toBeVisible();
    await expect(page.getByText("pranay@signoz.io")).toBeVisible();
    await expect(page.getByText(/Source Citations & Verification Evidence/i)).toBeVisible();

    // 6. Draft Cold Email in Email Studio
    await page.getByRole("link", { name: /Draft Cold Email/i }).click();
    await expect(page).toHaveURL(/\/emails\?founderId=/);

    await page.getByRole("button", { name: /Generate Personalized Email/i }).click();
    await expect(page.getByText(/Generated grounded email draft/i)).toBeVisible();

    const subjectInput = page.getByPlaceholder("Email subject line");
    await expect(subjectInput).toHaveValue(/SigNoz/);
    await subjectInput.fill("Backend Engineer interested in SigNoz observability");

    await page.getByRole("button", { name: /Save Draft/i }).click();
    await expect(page.getByText(/Draft edits saved/i)).toBeVisible();

    await page.getByRole("button", { name: /Approve Draft/i }).click();
    await expect(page.getByText(/Draft approved/i)).toBeVisible();

    await page.getByRole("button", { name: /Send Test to Self/i }).click();
    await expect(page.getByText(/Test email recorded in safe dry-run mode/i)).toBeVisible();

    // 7. Outreach CRM status update
    await page.getByRole("link", { name: /Open Outreach CRM/i }).click();
    await expect(page).toHaveURL(/\/outreach/);
    await expect(page.getByText("Pranay Prateek").first()).toBeVisible();

    await page
      .locator("form select")
      .first()
      .selectOption("Replied");
    await page
      .getByPlaceholder("Record conversation takeaways, referral context, or next steps...")
      .fill("Replied positively to intro outreach.");
    await page.getByRole("button", { name: /Update Outreach Record/i }).click();
    await expect(page.getByText(/Outreach CRM record updated/i)).toBeVisible();
    await expect(page.getByText(/Updated outreach status for Pranay Prateek/i)).toBeVisible();

    // 8. Live Dashboard verification
    await page.getByRole("link", { name: "Dashboard" }).click();
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.getByText("Curated Startups")).toBeVisible();
    await expect(page.getByText("97", { exact: true })).toBeVisible();
    await expect(page.getByText("Replies Recorded")).toBeVisible();

    // 9. Mobile responsiveness check (375x812)
    await page.setViewportSize({ width: 375, height: 812 });
    const mobileMenuBtn = page.getByRole("button", { name: "Open navigation" });
    await expect(mobileMenuBtn).toBeVisible();
    await mobileMenuBtn.click();
    await expect(page.getByRole("button", { name: "Close navigation" })).toBeVisible();
  });
});
