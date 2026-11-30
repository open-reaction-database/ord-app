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
import { fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { renderWithReaction } from '#testing/renderWithReaction.tsx';
import { ReactionValidationResult } from './ReactionValidationResult.tsx';

describe('ReactionValidationResult', () => {
  it('shows pluralized error and warning counts when the reaction is invalid', () => {
    const { getByText } = renderWithReaction(<ReactionValidationResult />, {
      editable: true,
      record: {
        is_valid: false,
        validation: {
          errors: [{ text: 'a' }, { text: 'b' }],
          warnings: [{ text: 'c' }],
          info: [{ text: 'd' }, { text: 'e' }, { text: 'f' }],
        },
      },
    });
    expect(getByText('2 errors')).toBeInTheDocument();
    expect(getByText('1 warning')).toBeInTheDocument();
    expect(getByText('3 suggestions')).toBeInTheDocument();
  });

  it('shows the counts of a valid reaction with only suggestions, and lists them', async () => {
    const { getByRole, findByText, queryByText } = renderWithReaction(
      <ReactionValidationResult />,
      {
        editable: true,
        record: {
          is_valid: true,
          validation: {
            errors: [],
            warnings: [],
            info: [{ text: 'Suggestion: add a doi' }],
          },
        },
      },
    );
    expect(queryByText('Reaction is Valid')).not.toBeInTheDocument();
    expect(getByRole('button', { name: /1 suggestion/ })).toHaveTextContent(
      '0 errors0 warnings1 suggestion',
    );
    fireEvent.click(getByRole('button', { name: /1 suggestion/ }));
    expect(await findByText('Suggestion: add a doi')).toBeInTheDocument();
  });

  it('shows no badge for a reaction that carries no validity, such as a template', () => {
    const { queryByText } = renderWithReaction(<ReactionValidationResult />, {
      reactionId: 'template_1',
      isTemplate: true,
    });
    expect(queryByText(/Reaction is/)).not.toBeInTheDocument();
  });

  it('shows neither an error nor a warning count when the reaction is valid', () => {
    const { queryByText } = renderWithReaction(<ReactionValidationResult />, {
      editable: true,
      record: { is_valid: true, validation: null },
    });
    expect(queryByText(/error/)).not.toBeInTheDocument();
    expect(queryByText(/warning/)).not.toBeInTheDocument();
    expect(queryByText(/suggestion/)).not.toBeInTheDocument();
  });
});
