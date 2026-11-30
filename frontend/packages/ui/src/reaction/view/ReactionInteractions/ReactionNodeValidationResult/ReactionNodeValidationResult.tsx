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
import type { ReactionPathComponents } from '#reaction/model/reactionPathComponents.ts';
import type {
  ErrorWarningMessage,
  ErrorWarningMessageWithPath,
  ReactionValidation,
} from '#reaction/model/reactions.types.ts';
import { Badge, Flex, Text, Tooltip } from '@mantine/core';
import classes from './reactionNodeValidationResult.module.scss';
import { useMemo } from 'react';
import { useReactionSnapshotField } from '#reaction/provider/reactionProvider.hooks.ts';

interface ReactionNodeValidationResultProps {
  pathComponents: ReactionPathComponents;
}

interface ReactionNodeValidationResultDisplayProps extends ReactionNodeValidationResultProps {
  validation: ReactionValidation;
}

interface ReactionNodeValidationTooltipContentProps {
  messages: Array<ErrorWarningMessageWithPath>;
}

function ReactionNodeValidationTooltipContent({
  messages,
}: Readonly<ReactionNodeValidationTooltipContentProps>) {
  return (
    <Flex
      direction="column"
      gap="xs"
      className={classes.tooltipContent}
    >
      {messages.map(message => (
        <Flex
          align="center"
          key={`${message.path.toString()}_${message.text}`}
          direction="row"
          wrap="wrap"
          gap="xs"
        >
          {message.path.length > 0 && (
            <Text className={classes.path}>{message.path.join('.')}:</Text>
          )}
          <Text>{message.text}.</Text>
        </Flex>
      ))}
    </Flex>
  );
}

function filterErrorWarningMessagesByPath(
  messages: Array<ErrorWarningMessage>,
  pathComponents: ReactionPathComponents,
): Array<ErrorWarningMessageWithPath> {
  const messagesWithPath = messages.filter(
    item => 'path' in item && item.path.toString().includes(pathComponents.toString()),
  ) as Array<ErrorWarningMessageWithPath>;

  return messagesWithPath.map(item => ({
    ...item,
    path: item.originalPath.split('.').slice(pathComponents.length),
  }));
}

// One badge per severity, in the order they show.
const SEVERITY_BADGES = [
  { severity: 'errors', color: 'red', tooltip: classes.errorTooltip },
  { severity: 'warnings', color: 'yellow', tooltip: classes.warningTooltip },
  { severity: 'info', color: 'blue', tooltip: classes.infoTooltip },
] as const;

export function ReactionNodeValidationResultDisplay({
  pathComponents,
  validation,
}: Readonly<ReactionNodeValidationResultDisplayProps>) {
  const badges = useMemo(
    () =>
      SEVERITY_BADGES.map(badge => ({
        ...badge,
        messages: filterErrorWarningMessagesByPath(
          validation[badge.severity],
          pathComponents,
        ),
      })).filter(badge => badge.messages.length > 0),
    [pathComponents, validation],
  );

  return badges.map(({ severity, color, tooltip, messages }) => (
    <Tooltip
      key={severity}
      multiline
      label={<ReactionNodeValidationTooltipContent messages={messages} />}
      classNames={{ tooltip }}
    >
      <Badge
        className={classes.badge}
        color={color}
      >
        {messages.length}
      </Badge>
    </Tooltip>
  ));
}

export function ReactionNodeValidationResult({
  pathComponents,
}: Readonly<ReactionNodeValidationResultProps>) {
  // Templates carry no validation; a reaction not yet loaded has none either.
  const validation = useReactionSnapshotField('validation');
  if (!validation) {
    return null;
  }

  return (
    <ReactionNodeValidationResultDisplay
      pathComponents={pathComponents}
      validation={validation}
    />
  );
}
