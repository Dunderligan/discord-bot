The Dunderligan Discord bot is a Discord bot made for the swedish Overwatch tournament Dunderligan.

Dunderligan runs for a few months every spring, where it should be available 24/7.
The bot runs in tandem with dunderligan.se, a separate website. Their API is documented here https://github.com/Dunderligan/web/blob/master/docs/api.md .

The Discord bot should be using the previously mentioned API, as well as a database containing everything Discord-related. If there is some other form of data that is needed but not only relevant to the bot, then that should instead be suggested to the website maintainers. There should also be a log of what the bot is doing.

The code of the bot should follow the SOLID-principles. First and foremost, the code should be stable and flexible enough to never have to be modified, only extended. This may mean that the code should be split up into multiple scripts, modules, and classes, and that is encouraged.

What the Discord bot should do:
- Handle checkins from players
    Players use a command to get a checkin prompt, where they fill in their Battletag.
    The Discord bot should then send the battletag, alongside their Discord ID and the ID of the current season,
    send an API request to dunderligan.se. 

    A player is expected to check in once during each season, at the beginning of it. A player should get informative, descriptive error messages
    depending on if they already checked in, their Battletag is invalid, or some other error occurs. 

    The player should after a successful checkin recieve the corresponding team role (potentially multiple), the captain role if they are the captain,
    as well as be renamed to their Battletag if they are the captain.

    The checked in players should maybe be stored locally in a database.

- Create channels, roles, and categories for a season, starting with deleting the previously created channels and roles (it is very important that only objects
created by this discord object is removed. Therefore, it should access a database.) Afterwards, it creates a role for each team, and then create three categories per division.
    The exact contents of each division is decided by me, so you can leave corresponding functions empty.
    Created objects should be saved to a database, so it can more easily be accessed.
    Since this is a process that takes time, and is important, it should be robust.
    Keep in mind rate limitations from Discord and potential errors.

- Handle match-booking (not yet implemented)
    Players should be able to book their matches with the bot.
    A captain (or a player) should be able to run a command which gives them a prompt to book a match. They would 
    first have to pick which match, which is decided by what teams the player belongs to. Then, it should fetch potential matches from the website.
    When the player has picked a match, they should recieve a new prompt where they can pick a date and time for the match to be played.
    The matches should be limited to what period of time they may be rebooked to, as each match is expected to be played during a certain week.
    When the player finishes the proposal, (perhaps they can send multiple at the same time), all opponent captains (and managers) should either recieve a DM from the bot with the proposal where they can either accept or deny the proposal, or they are pinged in the Discord server instead.

    A rejected proposal tells the opponents that their proposal was rejected, and that they should try another date or time.
    A successful proposal should tell the opponents that the match has been booked. It should also update a message in a certain text channel which keeps track of all booked matches that have not yet been played. It should also set the match date and time on the website using the API. 

    The match booking should be logged so that admins may access it. The log should keep track of all proposals that have been sent, containing dates, times, and who sent it, as well as rejections/acceptance (who accepted/rejected?).

- Handle match-rescheduling (not yet implemented)
    Players should be able to reschedule booked matches that have not yet been played. It should follow the same logic as the previous function, only that the match is instead rescheduled. While the proposal is pending, the old match date and time stands. 
    Players should only be able to reschedule to another date and time, and only within the week.
    This should also be logged.
    Admins should be able to reschedule to any date.

- Handle result reporting (not yet implemented)
    Players should be able to report results from a match.
    Functioning the same way as booking a match, a player should run a command and get a prompt.
    The should report the score (if it's not already available on the website, in that case it should be shown so they can validate it!)
    For each map that has been played, during the group stages there are always three maps, but in playoffs it can vary from 3 to 10, the replay code should be attached, alongside the map name. The map names could be a drop-down select.
    The player also has to select a MVP from the opponent team. This could either be a drop-down or a text field.
    Both players are expected to report the result. However, if the opponent has already reported score and replay codes, then the player does not have to do it.
    They should see the score and codes so they can validate.
    The first player reporting a result has to include score, replay codes and map names. Both players have to include opponent MVP.
    When one player has reported the result, a message should be sent in a specific pre-determined Discord channel, on the form of:
        Team name 1 ||X-X|| Team name 2
        Team name 1 MVP: MVP 1 name
        Team name 2 MVP: pending

        Replay codes:
        Map 1 name: Replay code 1
        etc.

    Once the second team has reported the result, the other teams MVP should be appended.
    This should be logged, describing every time someone has reported the results, what they reported, when they did it, and who did it.
    There should be an Admin-command that returns every match that is supposed to have been played (booked with an older date) where at least one team has not
    yet reported the results.


Decisions (2026-12-31):
- Permissions: All players in a team, as well as its managers, may book, reschedule, and report. Admins are a specific Discord role, which should be configurable.
- Proposals: Opponents are pinged in the Discord server, not sent DMs. One acceptance is enough.
- Disputed results: A simple button cancels the reporting process. The players contact admins themselves.
- Season setup: The layout described in docs/legacy/cogs/_setup.py is correct, with three categories per division (info, clubhouse, voice channels).
- Old seasons: Everything the bot created for the previous season is deleted, including chat history. Persistent channels that exist between seasons must never be touched.
- Replay codes, map names, and MVPs: Should be stored on the website. Support is being requested from the website maintainer.
- Notifications: YouTube and Twitch notifications are wanted, but are low priority.
- Hosting: Docker on a dedicated server. Uptime is good but not guaranteed, so the bot has to recover after downtime.
- Timeline: Checkin might open in early March 2027.

Open questions:
- Match week: Not defined anywhere yet. Working assumption is that the website provides a preliminary date, and that rebooking is only allowed within the same week. To be discussed with others before match-booking is built.

Decisions, continued:
- Captains are renamed to their Battletag without the # and numbers.
- There is a separate Discord server for testing.
- Observers are a configurable role, and only see the info category of each division.
- The admin role can see and write in all private channels.
