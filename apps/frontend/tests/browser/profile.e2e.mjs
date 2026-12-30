import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("save, review and revisit career facts without promoting planned work", async ({
  page,
}, info) => {
  test.skip(
    process.env.DISPOSABLE_REGISTRATION !== "1",
    "Disposable accounts only",
  );
  test.setTimeout(150000);
  const button = (name) => page.getByRole("button", { name, exact: true });
  const section = (name) =>
    page
      .getByRole("navigation", { name: "Profile sections" })
      .getByRole("button", { name });
  const email = `test-${randomUUID()}@example.com`;
  const password = randomUUID();
  await page.goto("/register");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await button("Create account").click();
  await page.getByRole("link", { name: "Sign in", exact: true }).click();
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await button("Sign in").click();
  await button("Career profile").click();
  await page.getByLabel("Display name").fill("Alex Example");
  await page.getByLabel("Target roles").fill("Backend developer, Data analyst");
  await button("Save profile").click();
  await button("Manage skills").click();
  await button("Add skill").click();
  await page.getByLabel("Search skills").fill("postgres");
  await page
    .getByRole("combobox", { name: "Skill", exact: true })
    .selectOption({ label: "PostgreSQL" });
  await page.getByLabel("Self-rating").selectOption("3");
  await button("Save skill").click();
  await expect(page.getByText("PostgreSQL", { exact: true })).toBeVisible();
  await section("Projects").click();
  await button("Add project").click();
  await page.getByLabel("Project name").fill("Campus planner");
  await page
    .getByLabel("Description")
    .fill("Design a timetable for study groups.");
  await button("Save project").click();
  await button("Review entries").click();
  await expect(
    page.getByRole("checkbox", { name: /Campus planner/ }),
  ).toBeDisabled();
  await page.getByRole("checkbox", { name: /PostgreSQL/ }).check();
  await button("Confirm selected (1)").click();
  await expect(page.getByText(/Review 1 saved/)).toBeVisible();
  await page.reload();
  await button("Career profile").click();
  await expect(
    page.getByRole("heading", { name: "Alex Example" }),
  ).toBeVisible();
  await section("Projects").click();
  await button("Edit").click();
  await page.getByLabel("Project status").selectOption("ongoing");
  await page
    .getByLabel("Description")
    .fill("Building a timetable for study groups.");
  await button("Save project").click();
  await button("Review entries").click();
  await page.getByRole("checkbox", { name: /Campus planner/ }).check();
  await page.getByRole("checkbox", { name: /PostgreSQL/ }).check();
  await button("Confirm selected (2)").click();
  await expect(page.getByText(/Review 2 saved/)).toBeVisible();
  await expect(page.getByText("2 of 2 entries confirmed")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: info.outputPath("profile.png"),
    fullPage: true,
  });
  await section("Education").click();
  await button("Add education").click();
  await page.getByLabel("Institution").fill("Test College");
  await page.getByLabel("Qualification").fill("BSc");
  await page.getByLabel("Start date").fill("2024-04-01");
  await page.getByLabel("End date").fill("2023-04-01");
  await button("Save education").click();
  await expect(page.locator("form").getByRole("alert")).toContainText(
    "End date must be",
  );
  await button("Cancel").click();
  await section("Projects").click();
  await button("Remove").click();
  await button("Remove permanently").click();
  await expect(page.getByText("Entry removed.")).toBeVisible();
  await button("Account settings").click();
  if (process.env.SYNTHETIC_RESUME) {
    await button("Career paths").click();
    await expect(
      page.getByRole("article", { name: "Backend development" }),
    ).toContainText("20%");
    await expect(
      page.getByRole("article", { name: "Data analytics" }),
    ).toContainText("0%");
    await page.getByLabel("Second path").selectOption("data");
    await button("Compare paths").click();
    await expect(
      page.getByRole("article", { name: "Data engineering" }),
    ).toContainText("1 of 5 documented");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.screenshot({
      path: info.outputPath("paths.png"),
      fullPage: true,
    });
    await button("Save plan for Backend development").click();
    const plans = page.getByRole("region", { name: "Learning plans" });
    await expect(plans).toContainText("0 of 5 tasks complete");
    const task = plans.getByRole("checkbox").first();
    await task.click();
    await expect(plans).toContainText("1 of 5 tasks complete");
    await expect(plans).toContainText("12 of 14 hours left");
    await page.reload();
    await button("Career paths").click();
    await button("Open plan for Backend development").click();
    await expect(task).toBeChecked();
    await task.click();
    await expect(plans).toContainText("0 of 5 tasks complete");
    await task.click();
    await expect(plans).toContainText("1 of 5 tasks complete");
    await expect(
      plans.getByRole("link", { name: "Project guide" }),
    ).toHaveAttribute("href", "https://fastapi.tiangolo.com/tutorial/");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await plans.screenshot({ path: info.outputPath("roadmap.png") });
    await button("Account settings").click();
    await button("Resumes").click();
    await expect(button("Choose file")).toBeEnabled();
    const input = page.getByLabel("Resume file");
    await input.setInputFiles({
      name: "demo.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("synthetic"),
    });
    await expect(page.getByText(/Choose a nonempty/)).toBeVisible();
    await input.setInputFiles({
      name: "synthetic.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.from(process.env.SYNTHETIC_RESUME, "base64"),
    });
    await button("Upload and review").click();
    const skills = page.getByRole("textbox", { name: "Skills", exact: true });
    await expect(skills).toHaveValue("Python and SQL", { timeout: 20000 });
    await skills.fill("Python and PostgreSQL");
    await button("Save corrections").click();
    await expect(page.getByText(/Draft saved/)).toBeVisible();
    await page.reload();
    await button("Resumes").click();
    await page.getByRole("button", { name: /PDF .*Ready/ }).click();
    await expect(skills).toHaveValue("Python and PostgreSQL");
    await page.locator("summary").first().click();
    await expect(
      page.getByText("Python and SQL", { exact: true }),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.screenshot({
      path: info.outputPath("resumes.png"),
      fullPage: true,
    });
    await button("Account settings").click();
    await button("Job matching").click();
    await page
      .getByLabel("Job description")
      .fill(
        "Title: Data analyst\nCompany: Example Studio\nRequired: Postgres and SQL\nDocker",
      );
    await button("Review requirements").click();
    await page.getByLabel("Priority 3").selectOption("preferred");
    await button("Confirm requirements").click();
    await page.getByLabel("Resume source").selectOption({ index: 1 });
    await page.getByRole("checkbox", { name: /PostgreSQL/ }).check();
    await button("Compare evidence").click();
    await button("Create suggestions").click();
    await expect(page.getByText("Skills include PostgreSQL.")).toBeVisible({
      timeout: 15000,
    });
    await button("Reject").click();
    await expect(button("Reject")).toHaveAttribute("aria-pressed", "true");
    await button("Accept").click();
    await expect(button("Accept")).toHaveAttribute("aria-pressed", "true");
    await page.screenshot({
      path: info.outputPath("tailoring.png"),
      fullPage: true,
    });
    await expect(page.getByText("38.46%", { exact: true })).toHaveCount(2);
    await expect(page.getByText("missing", { exact: true })).toHaveCount(2);
    await expect(page.getByText(/does not predict shortlisting/)).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.screenshot({
      path: info.outputPath("matching.png"),
      fullPage: true,
    });
    await page.reload();
    await button("Job matching").click();
    await page.getByRole("button", { name: /38.46%/ }).click();
    await expect(button("Accept")).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByText(/does not predict shortlisting/)).toBeVisible();
    await button("Approve and save version").click();
    const preview = page.getByRole("region", { name: "Approved resume" });
    await expect(preview).toContainText("Skills include PostgreSQL.");
    await preview.screenshot({ path: info.outputPath("versions.png") });
    const downloading = page.waitForEvent("download", { timeout: 30000 });
    await button("Download PDF").click();
    const pdf = await downloading;
    expect(pdf.suggestedFilename()).toBe("resume-v1.pdf");
    await pdf.saveAs(info.outputPath("resume.pdf"));
    await button("Create another draft").click();
    await button("Accept").click({ timeout: 15000 });
    await button("Approve and save version").click();
    await expect(preview.locator("option")).toHaveCount(2);
    await preview.getByRole("combobox").selectOption("1");
    await expect(preview).toContainText("Skills include PostgreSQL.");
    await button("Career assistant").click();
    const assistant = page.getByRole("region", { name: "Career assistant" });
    await assistant
      .getByLabel("Question template")
      .selectOption("Is PostgreSQL a confirmed skill?");
    await button("Ask assistant").click();
    await expect(assistant).toContainText(
      "Your profile lists PostgreSQL as a confirmed skill [1].",
    );
    await expect(assistant.locator("blockquote")).toHaveText("PostgreSQL");
    await assistant.getByText("Source details").click();
    await expect(assistant).toContainText("Characters 1–10");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await assistant.screenshot({ path: info.outputPath("assistant.png") });
    await assistant.getByLabel("Your question").fill("Will I get hired?");
    await expect(assistant.getByRole("article")).toHaveCount(0);
    await button("Ask assistant").click();
    await expect(assistant).toContainText("Insufficient evidence");
    await button("Clear question").click();
    await expect(button("Ask assistant")).toBeDisabled();
    await button("Search evidence").click();
    const keywords = page.getByRole("searchbox", { name: "Keywords" });
    await keywords.fill("Postgres");
    await button("Search").click();
    const search = page.getByRole("region", { name: "Evidence search" });
    await expect(
      search.getByText("Confirmed fact", { exact: true }),
    ).toBeVisible();
    await expect(
      search.getByText("Approved resume", { exact: true }),
    ).toBeVisible();
    await expect(
      search.getByText("Job requirement", { exact: true }),
    ).toBeVisible();
    await search.screenshot({ path: info.outputPath("search.png") });
    await search.getByLabel("Search in").selectOption("resume");
    await button("Search").click();
    await expect(search.getByRole("article")).toHaveCount(1);
    await search.getByText("Source details").click();
    await expect(search.getByText(/sections\/0\/text/)).toBeVisible();
    await keywords.fill("UnlistedSkill");
    await keywords.press("Enter");
    await expect(search.getByText(/No matching evidence/)).toBeVisible();
    await search.getByLabel("Search in").selectOption("profile");
    await search.getByLabel("Search method").selectOption("hybrid");
    await keywords.fill("PostgreSQL");
    await button("Search").click();
    await expect(
      search.getByText("Confirmed fact", { exact: true }),
    ).toBeVisible({ timeout: 12000 });
    await expect(search.getByRole("status")).toContainText(
      process.env.EXPECT_MINILM === "1" ? "Hybrid · MiniLM" : "Keywords",
    );
    await search.screenshot({ path: info.outputPath("hybrid.png") });
    await button("Application tracker").click();
    const tracker = page.getByRole("region", { name: "Application tracker" });
    await tracker.getByLabel("Confirmed job").selectOption({ index: 1 });
    await button("Track job").click();
    await expect(tracker).toContainText("Application saved.");
    await button("Link resume").click();
    const resumeChoice = tracker.getByLabel("Approved resume version");
    await expect(resumeChoice.locator("option")).toHaveCount(3);
    await resumeChoice.selectOption({ index: 2 });
    await button("Preview selection").click();
    const linkedPreview = tracker.getByRole("region", {
      name: "Approved resume preview",
    });
    await expect(linkedPreview).toContainText("Skills include PostgreSQL.");
    await button("Save resume link").click();
    await expect(tracker).toContainText("Resume linked.");
    await button("Mark Applied").click();
    await expect(tracker).toContainText("Status updated to Applied.");
    await button("Edit details").click();
    await tracker.getByLabel("Recruiter contact").fill("Sam · sam@example.com");
    await tracker.getByLabel("Application date").fill("2025-01-15");
    await tracker.getByLabel("Follow-up time").fill("2025-01-16T09:30");
    await tracker
      .getByLabel("Private notes")
      .fill("Ask about the interview format.");
    await button("Save details").click();
    await expect(tracker).toContainText("Application details saved.");
    await expect(tracker).toContainText("Follow-ups due · 1");
    await tracker.getByLabel("Find role or company").fill("Studio");
    await tracker.getByLabel("Filter by status").selectOption("applied");
    await expect(tracker).toContainText("1 of 1");
    await button("Table").click();
    await expect(tracker.getByRole("table")).toContainText("Applied");
    await page.reload();
    await button("Job matching").click();
    await button("Application tracker").click();
    await tracker.getByRole("button", { name: /Data analyst/i }).click();
    await expect(tracker).toContainText("sam@example.com");
    await expect(tracker).toContainText("2025-01-15");
    await expect(tracker).toContainText("Ask about the interview format.");
    await button("Preview linked resume").click();
    await expect(linkedPreview).toContainText("Version 1");
    await button("Change resume").click();
    await resumeChoice.selectOption({ index: 1 });
    await button("Save resume link").click();
    await expect(tracker).toContainText("Resume v2");
    await button("Edit details").click();
    await expect(tracker.getByLabel("Follow-up time")).toHaveValue(
      "2025-01-16T09:30",
    );
    await tracker.getByLabel("Follow-up time").fill("");
    await button("Save details").click();
    await expect(tracker).toContainText("None scheduled");
    await expect(tracker).not.toContainText("Follow-ups due");
    await button("Mark Interview").click();
    const history = tracker.getByRole("list", { name: "Status history" });
    await expect(history.locator("strong")).toHaveText([
      "Interview",
      "Applied",
      "Saved",
    ]);
    await expect(button("Mark Applied")).toHaveCount(0);
    const rounds = page.getByRole("region", { name: "Interview rounds" });
    const agenda = page.getByRole("region", { name: "Upcoming interviews" });
    await button("Add round").click();
    await rounds.getByLabel("Round name").fill("Technical screen");
    await rounds.getByLabel("Interview time").fill("2090-03-12T10:30");
    await rounds.getByLabel("Preparation notes").fill("Review SQL joins");
    await button("Save round").click();
    await expect(agenda).toContainText("Technical screen");
    await button("Add round").click();
    await rounds.getByLabel("Round name").fill("Phone screen");
    await rounds.getByLabel("Interview mode").selectOption("phone");
    await rounds.getByLabel("Interview time").fill("2090-03-10T10:30");
    await button("Save round").click();
    await expect(agenda.getByRole("button")).toHaveCount(2);
    await page.reload();
    await button("Job matching").click();
    await button("Application tracker").click();
    await expect(agenda.getByRole("button").first()).toContainText(
      "Phone screen",
    );
    await agenda.getByRole("button").first().click();
    await expect(rounds).toContainText("Review SQL joins");
    await button("Edit Technical screen").click();
    await expect(rounds.getByLabel("Interview time")).toHaveValue(
      "2090-03-12T10:30",
    );
    await rounds.getByLabel("Interview time").fill("2090-03-13T12:00");
    await button("Save round").click();
    await expect(button("Edit Technical screen")).toBeVisible();
    await button("Edit Phone screen").click();
    await rounds.getByLabel("Round status").selectOption("completed");
    await rounds.getByLabel("Interview time").fill("2020-03-10T10:30");
    await button("Save round").click();
    await expect(rounds).toContainText("Interview history");
    await expect(agenda.getByRole("button")).toHaveCount(1);
    await expect(history.locator("strong")).toHaveCount(3);
    await rounds.screenshot({ path: info.outputPath("rounds.png") });
    await button("Remove Technical screen").click();
    await button("Keep round").click();
    await button("Remove Technical screen").click();
    await button("Delete round").click();
    await expect(agenda).toHaveCount(0);
    await expect(rounds).toContainText("Phone screen");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await tracker.screenshot({ path: info.outputPath("tracker.png") });
    await button("Unlink resume").click();
    await button("Keep link").click();
    await button("Unlink resume").click();
    await button("Confirm unlink").click();
    await expect(tracker).toContainText("No resume linked.");
    await button("Stop tracking").click();
    await tracker.getByRole("button", { name: "Cancel" }).click();
    await button("Stop tracking").click();
    await button("Delete tracking history").click();
    await expect(tracker).toContainText("No applications tracked yet.");
    await button("Mock interview").click();
    const practice = page.getByRole("region", { name: "Mock interview" });
    await practice.getByLabel("Practice job").selectOption({ index: 1 });
    await practice.getByLabel("Difficulty").selectOption("hard");
    await button("Start practice").click();
    await expect(practice).toContainText("0 of 4 answered");
    await expect(button("Submit answer")).toBeDisabled();
    await practice
      .getByLabel("Your answer")
      .fill("For example, I tested a query.");
    await button("Submit answer").click();
    await expect(practice).toContainText("2 of 4 cues found");
    await expect(practice).toContainText("Your preparation plan");
    await practice.screenshot({ path: info.outputPath("practice.png") });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.reload();
    await button("Job matching").click();
    await button("Mock interview").click();
    await button("Resume practice").click();
    await expect(practice).toContainText("1 of 4 answered");
    for (let i = 2; i <= 4; i++) {
      await practice
        .getByLabel("Your answer")
        .fill(
          "In my project I tested the change because our team needed results.",
        );
      await button("Submit answer").click();
      await expect(practice).toContainText(i + " of 4 answered");
      if (i < 4) await button("Next question").click();
    }
    await expect(practice).toContainText("Practice complete");
    await button("Back to practice history").click();
    await button("Review practice").click();
    await practice.getByText("Review saved answers").click();
    await expect(practice.locator("blockquote")).toHaveCount(4);
    await button("Remove practice").click();
    await button("Keep session").click();
    await button("Remove practice").click();
    await button("Delete session").click();
    await expect(practice).toContainText("No practice sessions yet.");
    await button("Account settings").click();
    await button("Resumes").click();
    await page.getByRole("button", { name: /PDF .*Ready/ }).click();
    await button("Remove resume").click();
    await button("Cancel").click();
    await button("Remove resume").click();
    await button("Remove permanently").click();
    await expect(page.getByText("Resume removed.")).toBeVisible();
    await button("Account settings").click();
  }
  await button("Sign out").click();
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();
});
