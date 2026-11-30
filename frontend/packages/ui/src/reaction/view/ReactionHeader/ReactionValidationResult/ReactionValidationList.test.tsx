/*
 * Copyright 2026 Open Reaction Database Project Authors
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
import { describe, it, expect } from 'vitest';
import { renderWithReaction } from '#testing/renderWithReaction.tsx';
import { ReactionValidationList } from './ReactionValidationList.tsx';
import type { ReactionValidation } from '#reaction/model/reactions.types.ts';

const validation: ReactionValidation = {
  errors: [{ text: 'Reaction inputs are required' }],
  warnings: [{ text: 'Consider adding a yield' }],
  info: [{ text: 'Suggestion: add a doi' }],
};

describe('ReactionValidationList', () => {
  it('lists the errors, then the warnings, then the suggestions when opened', () => {
    const { getByText } = renderWithReaction(
      <ReactionValidationList
        opened
        onClose={() => {}}
        validation={validation}
      />,
      { editable: true },
    );
    expect(getByText('Validation Results')).toBeInTheDocument();
    const error = getByText('Reaction inputs are required');
    const warning = getByText('Consider adding a yield');
    const suggestion = getByText('Suggestion: add a doi');
    expect(error.compareDocumentPosition(warning)).toBe(
      Node.DOCUMENT_POSITION_FOLLOWING,
    );
    expect(warning.compareDocumentPosition(suggestion)).toBe(
      Node.DOCUMENT_POSITION_FOLLOWING,
    );
  });

  it('does not render the drawer contents when closed', () => {
    const { queryByText } = renderWithReaction(
      <ReactionValidationList
        opened={false}
        onClose={() => {}}
        validation={validation}
      />,
      { editable: true },
    );
    expect(queryByText('Reaction inputs are required')).not.toBeInTheDocument();
  });
});
