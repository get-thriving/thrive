# Tasks Generation

Tasks generation is a periodic action. It takes the _templates_ that
are[habits](habits.md), [chores](chores.md), [metrics](metrics.md) or
[persons](prm/persons.md)and turns them into real [inbox tasks](core-entities/inbox-tasks.md).
As an extension,it generates [working mem](working-mem.md) entries, [time
plans](time-plans.md),and [journals](journals.md), along their associated
actioning tasks.

It is performed daily automatically, but can be triggerd at any time manually.

The day tasks are generated for is the one in the time zone you set for your
account. The tasks for a new day show up within the hour after your midnight.
A habit, chore, metric or person shared with you follows the day of its owner.

In the web app you can find info in the `Generate Tasks` left-hand side tab,
under _tools_. It lookssomething like this:

![Generate tasks: pick a date, and see the previous runs and what each one created](../assets/gen.png "Generate tasks: pick a date, and see the previous runs and what each one created")

You can select a time for which you want the tasks generated. This helps with
backfills and preparationof tasks for the future.

Otherwise you can configure generation to filter by type of entity, period, etc.
These are more advancedfilters, and are probably overkill for the majority of
cases.

After pressing the `Generate` button, new tasks are created.

The CLI command is called `gen-do` and has the same capabilities as the Web App.

The command is idempotent, so you can run it however many times you want and
it'll do the right thing.Furthermore it does not affect task status, or any
extra edits on a particular instance of a task.If any property of the habit
template which get copied over to the instance is modified, then the commandwill
take care to update the instance too. Only archived and removed tasks are
regenerated.
