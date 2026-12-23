// Copyright (C) 2026 Front Porch AI
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// This file is part of Front Porch AI.
//
// Front Porch AI is free software: you can redistribute it and/or modify
// it under the terms of the GNU Affero General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
//
// Front Porch AI is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
// GNU Affero General Public License for more details.
//
// You should have received a copy of the GNU Affero General Public License
// along with Front Porch AI. If not, see <https://www.gnu.org/licenses/>.

// Alice Worlds: the How worlds work rules card. Part of alice_worlds.dart.

part of '../alice_worlds.dart';

extension _AliceWorldsRules on _AliceWorldsScreenState {
  Widget _buildRules(BuildContext context) {
    final theme = Theme.of(context);
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.cardOf(context),
        border: Border.all(color: AppColors.borderSoftOf(context)),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const AliceSectionHead(title: 'How worlds work'),
          const SizedBox(height: 8),
          _rule(
            context,
            'World position.',
            'After an add, focus lands on the changed section. After a '
                'delete, focus lands on what is adjacent to it — because '
                'where you start the story is where you are.',
          ),
          _rule(
            context,
            'Name it yourself.',
            'Pressing + at any level prompts you to name that level. '
                'The AI never fills it in for you, and each scale you '
                'add is the boundary of what can be played in.',
          ),
          _rule(
            context,
            'Every field is + − your text.',
            'Every field carries + to add an instance and − to remove '
                'one, with your own text in it. At least one entry is kept.',
          ),
          Text(
            'Nothing hidden. No show-all gates. Labels are always '
            'visible; depth comes from scrolling and from these '
            'collapsible sections.',
            style: theme.textTheme.bodyMedium?.copyWith(color: theme.hintColor),
          ),
          const SizedBox(height: 16),
          Container(
            padding: const EdgeInsets.only(top: 14),
            decoration: BoxDecoration(
              border: Border(
                top: BorderSide(color: AppColors.borderSoftOf(context)),
              ),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.menu_book_rounded,
                  size: 20,
                  color: AppColors.porchAmberOf(context),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: InkWell(
                    onTap: () => context.read<AppState>().setIndex(2),
                    child: Text(
                      'Lore Book lives in creator. The full lore book is '
                      'in Creator\u2019s World section. Worlds is the '
                      'place ladder itself.',
                      style: theme.textTheme.bodyMedium?.copyWith(
                        color: theme.hintColor,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _rule(BuildContext context, String title, String body) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Text.rich(
        TextSpan(
          children: [
            TextSpan(
              text: '$title ',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            TextSpan(
              text: body,
              style: theme.textTheme.bodyMedium?.copyWith(
                color: theme.hintColor,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
