/*
 * Copyright 2024 Open Reaction Database Project Authors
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
import { Flex } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { useEffect } from 'react';
import { ReactionValidationBadge } from './ReactionValidationBadge.tsx';
import { ReactionValidationList } from './ReactionValidationList.tsx';
import { useReactionSnapshotField } from '#reaction/provider/reactionProvider.hooks.ts';
import { hasValidationFindings } from '#reaction/model/reactions.utils.ts';

export function ReactionValidationResult() {
  const [opened, { toggle, close }] = useDisclosure();
  const isValid = useReactionSnapshotField('is_valid');
  const validation = useReactionSnapshotField('validation') ?? null;
  const hasFindings = validation !== null && hasValidationFindings(validation);

  useEffect(() => {
    if (isValid) {
      close();
    }
  }, [isValid, close]);

  // Only a validated dataset reaction carries validity; a template has none to show.
  if (isValid === undefined) {
    return null;
  }

  return (
    <Flex>
      <ReactionValidationBadge
        isValid={isValid}
        validation={validation}
        onClick={toggle}
      />
      {hasFindings && (
        <ReactionValidationList
          opened={opened}
          validation={validation}
          onClose={close}
        />
      )}
    </Flex>
  );
}
