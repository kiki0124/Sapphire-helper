# Changelog

This file records notable changes to Sapphire Helper. The current development version is 6.4; the entries below describe unreleased work unless a release heading states otherwise.

Dates in release headings use day/month/year. Issue and pull-request links provide implementation context. Historical release entries are retained; this is not an exhaustive list of commits.

## Unreleased

### Added

### Fixed


### Notable Internal Changes


## [6.3](https://github.com/kiki0124/Sapphire-helper/compare/6.2...6.3) - 2/11/26

### Added
- Reminders now ignore posts that are unanswered ([#83](https://github.com/kiki0124/Sapphire-helper/issues/83))
- Error handling for failing to convert a member object.
- Runtime debugging for reminders ([#85](https://github.com/kiki0124/Sapphire-helper/issues/85))
- Runtime debugging for EPI
- Revised setup, deployment, configuration, command, architecture and contribution documentation.
- For messages using cv2, changed from `Recommended by @mention` -> `Recommended by [@username](user_profile_link)` ([#96](https://github.com/kiki0124/Sapphire-helper/issues/96))
- Auto detection of cluster downtime + live cluster tracking ([#99](https://github.com/kiki0124/Sapphire-helper/issues/99))
- Partial removal of prefix commands, only the bot's mention count as a prefix now. ([#100](https://github.com/kiki0124/Sapphire-helper/issues/100))
- Slowmode duration now accepts formatted input such as `1h` or `50m, 30s` etc.
- Improve Tag UX greatly ([#108](https://github.com/kiki0124/Sapphire-helper/issues/108))
- Changed page "notification sent successfully" response to use cv2.
- Improved ui and detection for sending automated *incomplete-post* messages.
- Show who solved a *NDR* post in the response.
- EPI now shows the issue that was resolved upon disabling it.
- Added hot reloading of specific extensions ([#104](https://github.com/kiki0124/Sapphire-helper/pull/104))
- Removed all prefix commands except for sync ([#117](https://github.com/kiki0124/Sapphire-helper/issues/117))
- Removed `/get_active_threads` command
- Added tracking of dashboard status ([#124](https://github.com/kiki0124/Sapphire-helper/issues/124))
- Added tracking of starting clusters (([#126])(https://github.com/kiki0124/Sapphire-helper/issues/126))
- Improved EPI disable (([#129])(https://github.com/kiki0124/Sapphire-helper/issues/129))
- Reminders now only sent once if there is no reply from another user (([#132])(https://github.com/kiki0124/Sapphire-helper/issues/132))

### Fixed
- Fixed `/unrelated` command not adding `not-solved` tag. ([#82](https://github.com/kiki0124/Sapphire-helper/issues/82))
- Fixed posts getting archived even though they should only be archived in an hour when using `/solved`
- Updated required discord.py version to `2.7.1` in `requirements.txt`
- Fixed RTDR owners being cleared and becoming unretrievable ([#93](https://github.com/kiki0124/Sapphire-helper/issues/93))
- Fixed `not solved` tag not being added when using `/tag use` ([#114](https://github.com/kiki0124/Sapphire-helper/issues/114))
- Fixed *Still need help* (*Cancel*) button not unsolving posts.
- Fixed lock/unlock commands not restoring original permission overwrites.

### Notable Internal Changes
- Removal of `members` (privileged) Intent ([#84](https://github.com/kiki0124/Sapphire-helper/issues/84))
- Simplifying and Optimising EPI ([#91](https://github.com/kiki0124/Sapphire-helper/issues/91))
- Removing certain DB Tables and Implementing Global Caches ([#94](https://github.com/kiki0124/Sapphire-helper/issues/94))
- Added `psutil` to `requirements.txt` ([#103](https://github.com/kiki0124/Sapphire-helper/issues/103))
- (In response to ([#94](https://github.com/kiki0124/Sapphire-helper/issues/94))), `pending_posts` can now be restored even after cache clear.
- Optimise regex searching for suggesting `/solved` command.
- Custom Max Cache for `sent_cmd_suggestion_posts` and `incomplete_msg_posts` ([#111](https://github.com/kiki0124/Sapphire-helper/issues/111))
- `pending_posts` and friends is renamed to `inactive_posts`


## 6.2 - 21/7/26

### Added
- Cv2 for majority of messages ([#49](https://github.com/kiki0124/Sapphire-helper/issues/49))
- `hasn't` to negative regex when auto suggesting `/solved` command
- Allow usage of `ping` command for non experts/dev/mod but with cooldown ([#48](https://github.com/kiki0124/Sapphire-helper/pull/48))
- Better debugging UX ([#63](https://github.com/kiki0124/Sapphire-helper/pull/63))
- Error logging for `task.loop` errors ([#64](https://github.com/kiki0124/Sapphire-helper/pull/64))
- `uptime` and `last_restarted` stats in `sh!stats`
- Reminders are now sent if the last message is more than 3 days ago, regardless if the last message was sent by the post owner or not.


### Fixed
- Bunch of bug fixes ([57](https://github.com/kiki0124/Sapphire-helper/pull/57))
- Fix `discord.Thread` not being able to resolve if a post is archived
- Fix `need-dev-review` button being able to be spammed multiple times. (Found by Calypso)
- Fix status-ping loop

### Notable Internal Changes
- Optimize `pending_post` loop ([51](https://github.com/kiki0124/Sapphire-helper/pull/51))
- Factor out log functions ([60](https://github.com/kiki0124/Sapphire-helper/pull/60))
- Simplify and reduce nesting in code ([61](https://github.com/kiki0124/Sapphire-helper/pull/61))
- Refactor and Improve tags ([65](https://github.com/kiki0124/Sapphire-helper/pull/65))
- Use UTC for all datetimes (except paging) ([69](https://github.com/kiki0124/Sapphire-helper/pull/69))
- Refactor reminders + close_abandoned_posts ([74](https://github.com/kiki0124/Sapphire-helper/pull/74))
- Change Backend in Paging ([78](https://github.com/kiki0124/Sapphire-helper/pull/78))

See the [commit history](https://github.com/kiki0124/Sapphire-helper/commits/main/) for all changes!
