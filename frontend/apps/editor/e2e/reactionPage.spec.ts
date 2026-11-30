/*
 * Copyright 2026 Open Reaction Database Project Authors
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
import { expect, test, type Page } from '@playwright/test';
import { seedReaction } from './seed.ts';
import { LOADER, PREVIEW, waitForReactionPageToSettle } from './settle.ts';

/**
 * What differs between runs: the footer's year. The fixture sets its own reaction ID, since
 * one the upload assigned would change the heading's width, and with it the layout beside it.
 */
function changingContent(page: Page) {
  return [page.getByText(/Copyright \d{4}/)];
}

let reactionUrl: string;

test.beforeAll(async ({ request }) => {
  const { datasetId, reactionId } = await seedReaction(request);
  reactionUrl = `/datasets/${datasetId}/reactions/${reactionId}`;
});

test.beforeEach(async ({ page }) => {
  await page.goto(reactionUrl, { waitUntil: 'domcontentloaded' });
  await expect(page.getByText('acid', { exact: true }).first()).toBeVisible({
    timeout: 30_000,
  });
});

test('switches between the tabs and list views', async ({ page }) => {
  await page.getByText('List', { exact: true }).click();
  await expect(page.getByRole('radio', { name: 'List' })).toBeChecked();
  await page.getByText('Tabs', { exact: true }).click();
  await expect(page.getByRole('radio', { name: 'Tabs' })).toBeChecked();
});

test('opens an entity in the drawer and closes it', async ({ page }) => {
  await page.getByRole('button', { name: 'Edit', exact: true }).first().click();
  const drawer = page.getByRole('dialog');
  await expect(drawer).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(drawer).toBeHidden();
});

test.describe('appearance', () => {
  // A missing baseline is written by the attempt that finds it missing; a retry would then
  // match it and pass, so these tests do not retry.
  test.describe.configure({ retries: 0 });
  // Tall enough for the whole reaction page (about 1040 px), so the footer, which is fixed
  // to the bottom of the viewport, sits below the content. A full-page capture of a shorter
  // viewport would draw the footer at the viewport's bottom edge, over the content.
  test.use({ viewport: { width: 1280, height: 1080 } });
  // The baselines are rendered on CI's Linux runner; fonts and antialiasing differ
  // elsewhere, so a local comparison would fail on rendering alone.
  test.skip(
    !process.env.CI,
    'Screenshots are compared only in CI, where the baselines are made.',
  );

  test('looks the same', async ({ page }) => {
    await waitForReactionPageToSettle(page);
    await expect(page).toHaveScreenshot('reaction-page.png', {
      mask: changingContent(page),
    });
    await page.getByRole('button', { name: 'Edit', exact: true }).first().click();
    const drawer = page.getByRole('dialog');
    await expect(drawer).toBeVisible();
    // The drawer shows the first input's single component preview.
    await expect(drawer.locator(LOADER)).toHaveCount(0);
    await expect(drawer.locator(PREVIEW)).toHaveCount(1);
    await expect(page).toHaveScreenshot('reaction-drawer.png', {
      mask: changingContent(page),
    });
  });

  test('lists the validation findings the same', async ({ page }) => {
    await waitForReactionPageToSettle(page);
    // The fixture reaction has one error, one warning, and one suggestion.
    await page.getByRole('button', { name: /suggestion/ }).click();
    await expect(
      page
        .getByRole('dialog')
        .getByText(
          'Suggestion: add a doi, patent, or publication_url to the reaction provenance',
        ),
    ).toBeVisible();
    await expect(page).toHaveScreenshot('reaction-validation.png', {
      mask: changingContent(page),
    });
  });
});
