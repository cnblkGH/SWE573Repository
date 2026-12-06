# AI output 39: banning users (#57)

The AI assistant's explanations and code snippets for #57, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 39.

# Part 1: what the issue needs

## 1. Where the ban lives

Django's `User` can't get new fields without a custom user model, which is hard to add to a running project. A `Profile` linked one-to-one to the user holds the ban: banned, the reason, when and by whom. It is created the first time it is needed. `is_active` is left alone, because Django treats inactive users as unknown at login, and then the user couldn't be told why.

## 2. Banning in the admin

The user list in the admin gets two actions:

- "Ban the selected users": a confirmation page asks for the reason shown to the user; staff accounts and your own account are skipped with a message, so moderators can't lock each other or themselves out.
- "Lift the ban": clears the ban.

The list gets a "Suspended" column and filter, and the user page shows the ban read only.

## 3. Logging the user out

A ban must reach someone who is logged in right now. The sessions are stored in the database, so banning goes through them and deletes the ones that belong to the user; their next request is anonymous.

## 4. The login

The login form checks the password first. Only when it is right and the account is banned, the user is not logged in but sent to "Account suspended" with the reason. A wrong password gives the normal error, so nobody can find out which accounts are banned without the password. The suspended page knows which account it is about from the login attempt (a value in the session), and sends anyone else to the login. That value is forgotten as soon as someone logs in successfully on the same browser, and a logged-in user opening the page is sent to the home page; otherwise the next person to log in there could still write to the moderators in the banned user's name.

## 5. Writing to the moderators

The site sends no email, so the suspended page has a form; the messages are stored as `ModeratorMessage` and listed in the admin with a link to the sender, the reason for their ban and whether they are still suspended. A moderator who reads a message can answer it right there: "Lift the ban of the senders and mark as handled" lifts the ban and marks all their messages as handled; "Mark as handled" closes a message without lifting the ban. The "Needs attention" box on the admin start page (#56) also counts the unhandled messages ("2 messages from banned accounts"), linked to the list filtered to them, so they aren't missed. To keep it from being used for spam, a user can have at most three unhandled messages. If the moderators lift the ban, the user can log in again.

## 6. Contributions stay

Banning changes nothing about the user's crafts, stories or comments; staff hide them separately if needed.

## 7. Tests

The confirmation step, the ban with its reason and who, logging out a logged-in user (and not the moderator), staff and yourself skipped, contributions staying; the right password leading to the suspended page, the reason and form, the wrong password, writing to the moderators, the message limit, the page without a login attempt, and lifting the ban.

# Part 2: snippets

## Ending the sessions

```python
def end_sessions(user):
    ended = 0
    for session in Session.objects.filter(expire_date__gt=timezone.now()):
        if session.get_decoded().get("_auth_user_id") == str(user.pk):
            session.delete()
            ended += 1
    return ended
```

## The login

```python
def form_valid(self, form):
    user = form.get_user()
    if bans.active_ban(user) is not None:
        self.request.session[bans.SESSION_KEY] = user.pk
        return redirect("account_suspended")
    messages.success(self.request, f"Welcome back, {user.username}.")
    return super().form_valid(form)
```

## Closing the page after another login

```python
def account_suspended(request):
    if request.user.is_authenticated:
        request.session.pop(bans.SESSION_KEY, None)
        return redirect("home")
    ...
```

## Who can be banned

```python
def can_ban(user, staff):
    return not (user.is_staff or user.is_superuser or user.pk == staff.pk)
```
