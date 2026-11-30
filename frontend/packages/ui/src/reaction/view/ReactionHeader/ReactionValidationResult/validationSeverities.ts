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
import type { ReactionValidation } from '#reaction/model/reactions.types.ts';

export type ValidationSeverity = keyof ReactionValidation;

// In the order the badge counts them and the list shows them, each with the noun for one
// finding.
export const VALIDATION_SEVERITIES: ReadonlyArray<{
  severity: ValidationSeverity;
  noun: string;
}> = [
  { severity: 'errors', noun: 'error' },
  { severity: 'warnings', noun: 'warning' },
  { severity: 'info', noun: 'suggestion' },
];
