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
import clsx from 'clsx';
import { CrossCircleIcon, InfoCircleIcon, WarningIcon } from '#theme/icons/index.ts';
import classes from './reactionValidationResult.module.scss';
import type { ValidationSeverity } from './validationSeverities.ts';

export function ValidationSeverityIcon({
  severity,
}: Readonly<{ severity: ValidationSeverity }>) {
  switch (severity) {
    case 'errors':
      return <CrossCircleIcon className={classes.icon} />;
    case 'warnings':
      return <WarningIcon className={classes.icon} />;
    case 'info':
      return <InfoCircleIcon className={clsx(classes.icon, classes.info)} />;
  }
}
