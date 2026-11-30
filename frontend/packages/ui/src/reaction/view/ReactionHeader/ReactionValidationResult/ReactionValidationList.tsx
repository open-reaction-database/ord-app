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
import { Anchor, Drawer, Flex, Text } from '@mantine/core';
import {
  type ErrorWarningMessage,
  type ReactionValidation,
} from '#reaction/model/reactions.types.ts';
import { reactionFlatPathToSidebars } from '#reaction/model/reactions.utils.ts';
import classes from './reactionValidationResult.module.scss';
import { useDrawer } from '#reaction/provider/reactionProvider.hooks.ts';
import { ValidationSeverityIcon } from './ValidationSeverityIcon.tsx';
import {
  VALIDATION_SEVERITIES,
  type ValidationSeverity,
} from './validationSeverities.ts';

interface ReactionValidationListProps {
  opened: boolean;
  onClose: () => void;
  validation: ReactionValidation;
}

interface ErrorWarningMessageDisplayProps {
  message: ErrorWarningMessage;
  onClose: () => void;
  severity: ValidationSeverity;
}

function ErrorWarningMessageDisplay({
  message,
  severity,
  onClose,
}: Readonly<ErrorWarningMessageDisplayProps>) {
  const drawer = useDrawer();
  const onClick = () => {
    if ('path' in message) {
      onClose();
      drawer.set(reactionFlatPathToSidebars(message.path));
    }
  };
  return (
    <Flex
      align="flex-start"
      wrap="wrap"
      gap="xs"
    >
      <ValidationSeverityIcon severity={severity} />
      <Text className={classes.path}>
        {'path' in message && (
          <Anchor onClick={onClick}>{message.originalPath}:</Anchor>
        )}
      </Text>
      <Text>{message.text}</Text>
    </Flex>
  );
}

export function ReactionValidationList({
  opened,
  onClose,
  validation,
}: Readonly<ReactionValidationListProps>) {
  return (
    <Drawer
      opened={opened}
      position="right"
      onClose={onClose}
      classNames={{ content: classes.sidebar, title: classes.title }}
      title="Validation Results"
    >
      <Flex
        direction="column"
        gap="xs"
      >
        {VALIDATION_SEVERITIES.flatMap(({ severity }) =>
          validation[severity].map((message, index) => (
            <ErrorWarningMessageDisplay
              message={message}
              severity={severity}
              key={`${severity}_${message.text}_${index}`}
              onClose={onClose}
            />
          )),
        )}
      </Flex>
    </Drawer>
  );
}
