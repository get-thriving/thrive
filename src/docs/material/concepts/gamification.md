# Gamification

Thrive has a simple notion of
[gamification](https://en.wikipedia.org/wiki/Gamification) built in.It is
optional though, see below.

The focus is on completing [inbox tasks](core-entities/inbox-tasks.md) and [big
plans](big-plans.md). Every piece ofwork completed successfully scores one or
more points. The larger the work, the more points are scored.

Right now things look like:

* An easy difficulty inbox task - 1 point
* A medium difficulty inbox task - 2 points
* A hard difficulty inbox task - 5 points
* A big plan - 10 points

If a task or plan is completed unsuccesfully then the points are subtracted.

There's also a random "lucky puppy" bonus you get from time to time on
successful tasks. It is worthone point.

The points you score add up over time. There's a daily, weekly, monthly,
quarterly, yearly and lifetimetotal scores that Thrive tracks.

You can view the daily and weekly score summary in the Web UI:

![The account menu showing today's and this week's score](../assets/gamification-menu.png "The account menu showing today's and this week's score")

A more comprehensive view is shown in the gamification menu you get to by
clicking on the scores.You can see the current scores, as well as best
daily/weekly/monthly/quarterly/yearly ones so far,recorded for the last quarter,
year, and even the whole lifetime.

![The gamification page: scores by period, current, best this quarter, best this year and best ever](../assets/gamification-overview.png "The gamification page: scores by period, current, best this quarter, best this year and best ever")

If there's enough data, you can also see a graphical history of your scores.

![Gamification History](../assets/gamification-history.png)

Just for reference, the number of inbox tasks and big plans are also recorded
and shown.

## Streaks

A streak is the number of days in a row on which you got something done. There
are two of them:

* **Any task**: a day counts when you mark any
  [inbox task](core-entities/inbox-tasks.md) as done.
* **Any habit**: a day counts when you mark a task of any of your
  [habits](habits.md) as done. One habit is enough.

They show as one flame with two layers, in the top bar, with the points you
scored today next to it. The outside of the flame is for any task, and its core
is for any habit. A layer fills up once today counts, and is just an outline
while you can still make today count. If your workspace does not have habits
turned on, there is just the first streak.

The first task you finish in a day makes your streak a day longer, and Thrive
celebrates it with you: the flame lights up and the count goes up by one. Click
`I'm on it!` to get back to what you were doing. When you reach 7, 30 or 100 days,
or a full year, you also see the days that got you there.

Clicking on the flame leads to the gamification page, which has your best streaks
and the last weeks, day by day. There's also a `Streak` widget for the home page.

A few rules to know about:

* What counts is the day you mark the task as done, in your own timezone, and not
  the day it was due. A habit of yesterday that you mark as done today counts for
  today.
* A streak is not lost while today is still open. Until you get something done
  today it shows the days up to yesterday.
* If you reopen a task on the same day, the day might no longer count. Days that
  are over stay as they were.
* A [vacation](vacations.md) pauses both streaks. Its days don't break a streak,
  and don't add to it either, unless you get something done.
* Days on which none of your daily habits had a task, or on which they were all
  marked as inactive, pause the streak of any habit. Habits that are weekly or
  longer can add a day, but you never lose the streak because of them.

On hosted Thrive, a [notification](notifications.md) can tell you when a streak is
about to end.

Streaks do not give any points, and points do not change streaks.

When you turn gamification on, or start with it already on from before streaks
were around, the streaks are worked out from the tasks you finished in the last
year. This happens overnight, together with the other statistics.

## Enabling Gamification

Gamification is not everyone's cup of tea, hence it is optional. It is
controlled at the user level,not the workspace level, like many of the [other
features](feature-flags.md).

Like with all feature flags, disabling gamificaiton does not delete any data. It
just hides the currentdata, UI controls, and commands. It does however block the
recording of scores, hence any _progress_ youmake while gamification is disabled
won't get tracked.

At account creation time you can opt in or opt out of it:

![Account Creation](../assets/gamification-account-creation.png)

Similarly, later on you can enable or disable it from `Account` settings:

![The account page, with the Gamification feature flag in the user's feature flags section](../assets/user-feature-flags-overview.png "The account page, with the Gamification feature flag in the user's feature flags section")
