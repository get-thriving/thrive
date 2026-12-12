# Self-Hosting

> This document is a work in progress. Self-hosting works, and this document
describes> one way of doing things. There are more that I'd like to add in the
future!

Thrive natively support self-hosting, though at this moment only via the webapp,
PWA, anddesktop app surfaces. This document presents a number of alternative
ways to achieve this.

**Self-hosting** means you are running the Thrive application on your _own
infrastructure and
servers_ rather than using the [hosted version](https://get-thriving.com). This
gives you full control over your data and the application, but requires
managing the deploymentand maintenance yourself.

We've tried making the experience as smooth as possible, but realistically
self-hosting requires a modicum of tech knowledge. Even if you manage to follow
the instructions below, there are aspects of reliability, data recovery,
security, etc. that are tricky to get right. If you're unsure, the [hosted
version](https://get-thriving.com) aims to be respectful of you and focused on
privacy.

## With A Linux VPS Via Docker (Hetzner, DigitalOcean, etc)

There's many ways to self-host Thrive, but running it on a Linux VPS via Docker
is both general and flexibile. And also sufficiently high-level that even folks
that are not software developers can follow along.

### Groundwork

Before we properly begin, there are a couple of steps you need to take: getting
a VPS, getting and configuring a domain, getting a certificate for the domain, and
installing Docker.

If you're actively self hosting other aspects, you probably have some setup
already done, so you just need to adapt the following to your situation. If
you've self-hosted before, but not anymore, or even if you've never done it, the
setup should be straight-forward.

#### VPS

A VPS (Virtual Private Server) is a virtualized server that you can rent from
a cloud provider. It runs on their hardware but gives you full control over
the operating system and software, just like having your own dedicated
server. Popular VPS providers include
[Hetzner](https://www.hetzner.com/),[DigitalOcean](https://www.digitalocean.com/),
[Linode](https://www.linode.com/), and [Vultr](https://www.vultr.com/). The
_virtual_ part comes from the fact that the provider will typically use a
large and very powerful machine, that they then split into sections and rent
out. The main machine might have 128 cores and 256 GB of RAM, but they rent
it in increments of 2 cores and 4 GB of RAM to their customers. Each customer
runs a separate OS that is _totally_ separate from any other's on that machine.

For running Thrive, a basic VPS with 1-2 GB RAM and 1 CPU core should be
sufficientfor personal use. The providers above all offer plans starting around
$5-10/month.

> The big cloud providers like AWS, GCP or Azure have similar offerings (and
much more), but they tend to require a more involved setup and have slightly
higher prices for what we'd need.

Each provider has their own way of setting things up, but it should be fairly
straight forward to buy a VPS and get SSH and root access to it.

#### Docker

You'll also need Docker installed on your VPS. Docker is a platform for
running applications in containers - lightweight, isolated environments that
package up all the dependencies needed to run the software. Most VPS providers
offer OS images with Docker pre-installed, but if not, you can follow the[official
Docker installation guide](https://docs.docker.com/engine/install/) for your
Linux distribution.

#### A Domain [Optional]

Your VPS will typically be accessible via an [IP
Address](https://en.wikipedia.org/wiki/IP_address) such as `32.114.15.21`. You'll
probably want a domain like `my-thrive-instance.com` so accessing your instance
is simpler and more secure (because we'll also get a certificate for it).

So instead of going to something like `http://32.114.15.21` to work, you
canvisit to a much nicer `https://my-thrive-instance.com`.

The standard setup for Thrive requires a domain and a certificate, but it
also offers a way of running things without them. Also, if you've already got a
VPN and have setup a domain for it, you can adopt to steps to easily make it
work with them.

You can get a domain from registrars like
[Namecheap](https://www.namecheap.com/), [GoDaddy](https://www.godaddy.com/), or
[Google Domains](https://domains.google/). Most domains cost around $10-15 per
year, but you can find ones for as low as $2 per year.

After purchasing, you'll need to point your domain to your VPS by creating an `A
record` in your domain's DNS settings that points to your VPS's IP address. This
might look something like this:

![self hosted domain config](../assets/self-hosted-domain.png)

#### Certificate via LetsEncrypt's Certbot [Optional]

The most common way nowadays to get and use an HTTPs certificate is via[Let's
Encrypt](https://letsencrypt.org/). And [certbot](https://certbot.eff.org/) is
_the_ tool for actually obtaining and managing the certificate.

It's instructive to read about the effort, the concepts, and tools. But in truth,
you just need to look at the instructions from [other and
pip](https://certbot.eff.org/instructions?ws=other&os=pip&tab=standard).

At some point in that tutorial, you're going to run:

```bash
sudo certbot certonly --standalone
```

Which will ask you about the domain name you wish to obtain the certificatefor.
Enter your domain (say `my-thrive-instance.com`) and, if you've configured the
DNS settings correctly, you'll get two new files in:

```bash
/etc/letsencrypt/live/my-thrive-instance.com/fullchain.pem
/etc/letsencrypt/live/my-thrive-instance.com/privkey.pem
```

Don't forget to setup auto renewal from the instructions! Otherwise
the certificate _will expire in 90 days_. This is a low lifespan by design,to
force folks to be _on top of_ domain renewals!

### Preparation

With the groundwork out of the way, we can actually do something that is specific
to Thrive.

First, you need to download some configuration files to your machine. Putting
these files in your home directory should be enough:

```bash
wget https://github.com/get-thriving/thrive/releases/latest/download/compose.yaml
wget https://github.com/get-thriving/thrive/releases/latest/download/nginx.conf
wget https://github.com/get-thriving/thrive/releases/latest/download/webui.conf
wget https://github.com/get-thriving/thrive/releases/latest/download/webui.nodomain.conf
```

It's instructive to inspect them, and you are free to modify them, but there
should not be any need. These are standard Docker compose configs (a way to
run  multiple Docker images at once) and Nginx  config (a robust web server).

There is some configuration that's specific to your instance of Thrive
that you'll need to provide though. You'll need to create and edit an `.env` file
like so:

```bash
touch .env
echo "PUBLIC_NAME=Horia's Thrive" >> .env # Displayed publicly
echo "UNIVERSE=my-thrive-instance" >> .env # Use your own name here
echo "ENV=production" >> .env # Use your own name here
echo "INSTANCE=Horia" >> .env # Use your own name here
echo "DOMAIN=my-thrive-instance.com" >> .env # Use your own value here
echo "AUTH_TOKEN_SECRET=$(openssl rand -base64 32)" >> .env
echo "SESSION_COOKIE_SECRET=$(openssl rand -base64 32)" >> .env
```

When inspecting the `.env` file, it should look something like this:

```text
PUBLIC_NAME=Horia's Thrive
UNIVERSE=my-thrive-instance
ENV=production
INSTANCE=Horia
DOMAIN=my-thrive-instance.com
AUTH_TOKEN_SECRET=s6cfvG3E3vyzXjtIM/1I6+t9oM9pGBC6GG0O9L7XmiY=
SESSION_COOKIE_SECRET=FI3X/vjPJCUUeH+tu2OvhCQn7i1HyiVV2Vl4g/ce9DQ=
```

To check that `docker` has picked up the config and is correctly integratingit,
run `docker compose config` and check that no errors are reported.

#### Running Without The Domain [Optional]

If you don't want to use a domain, you can just not provide the
`DOMAIN` environment value, but also edit `ngnix.conf` and replace
`webui.conf`with `webui.nodomain.conf` - a one word change!

### Running Things

If you're using a Linux distribution that uses `systemd` (which most shouldbe
these days), you need to enable docker as a startup service like so:

```bash
sudo systemctl enable docker
```

Now, you just need to run things via

```bash
sudo docker compose up -d
docker compose logs -f
```

You'll then see some output like:

```text
[+] Running 3/3
... docker setting things up!
Attaching to frontend-1, webapi-1, webui-1
... output omitted
webui-1     | ================================================================================
webui-1     | Starting Jupiter WebUI:
webui-1     |   Version: 1.3.1
webui-1     |   Universe: my-thrive-instance
webui-1     |   Environment: production
webui-1     |   Instance: Horia's Thrive
webui-1     |   Hosting: self-hosted
webui-1     | ================================================================================
... output omitted
webapi-1    | ================================================================================
webapi-1    | Starting Jupiter WebAPI:
webapi-1    |   Version: 1.1.4
webapi-1    |   Universe: my-thrive-instance
webapi-1    |   Environment: production
webapi-1    |   Instance: Horia's Thrive
webapi-1    |   Hosting: self-hosted
webapi-1    | ================================================================================
... output omitted
webapi-1    | 2025-03-09 16:17:03 INFO     Uvicorn running ...
... output omitted
webui-1     | Remix App Server started at http://localhost:2000 (http://0.0.0.0:2000)
```

This signals that the services making up Thrive are running and healthy. It
should take less than a minute to get to this output. If there's any
errors, you're free to debug them, or reach out on our channels (GitHub issues,
Discord, etc) for help.

### Testing & Surfaces

You can now access thrive by visiting the IP address or domain associated with
your VPS.

The webapp, desktop app, mobile apps, and PWA are all supported ways of
interacting with yourself hosted version.

Whereas the webapp and PWA have a straightforward interactin pattern - visit
your domaina nd access the app, and optionally install the PWA that is specific
to this particular instance - the desktop app is designed to work with multiple
hosts as a unit.

When you open it, you'll see an option to pick a server on the login or init
screen,which will take you to something like this:

![Pick a server](../assets/self-hosting-pick-server.png)

You can enter the URL of your server (typically `https://your-domain.com`) and
the app will reconfigure to speak with it instead of the global hosted server.
You can always come back to the global one, or switch between several instances.

If the app can't reach the server it's configured for, the error screen also
has a "Change Server" button that takes you to the same picker.

The mobile apps work the same way. Both the desktop and mobile apps only
connect to `https://` servers, so your instance needs a certificate.

### Apps, Scripts, And AI Assistants

Thrive can be used programmatically, not just through its own apps. All three
ways work on a self-hosted instance with the standard setup, under your domain:

* **Scripts and programs** use the [API](../concepts/api.md) with an API key. It
  lives at `https://my-thrive-instance.com/api`, with live documentation at
  `https://my-thrive-instance.com/api/redoc`.
* **AI assistants** use the [MCP server](../concepts/mcp.md). An assistant that
  can sign in, such as Claude, connects to `https://my-thrive-instance.com/mcp`
  and sends you to your own Thrive to approve it. An assistant that cannot sign in
  uses an MCP key instead, with an address like
  `https://my-thrive-instance.com/mcp/v1/YOUR_KEY_HERE/mcp`.

The keys and the apps you have approved are managed from the Access page of your
instance, in the account menu. Each person on an instance manages their own.

A few things to know about this part of the setup:

* **The nginx config does the routing.** Besides `/api` and `/mcp`, the MCP
  server also answers a few paths at the root of your domain, which assistants use
  to sign in: `/authorize`, `/token`, `/.well-known/oauth-protected-resource`
  and `/.well-known/oauth-authorization-server`. The `webui.conf` you downloaded
  forwards them, and also turns an MCP key address into the form the server
  expects. If you put your own reverse proxy in front instead, you need to do the
  same.
* **It needs the domain.** The configuration for running
  [without a domain](#running-without-the-domain-optional) does not forward the
  MCP server. MCP keys and signing in need the standard setup, with a domain and a
  certificate.
* **Who needs to reach your server.** Assistants that run in the cloud, such as
  Claude on the web and ChatGPT, connect from the internet, so your instance must
  be reachable from there. Claude Code runs on your own machine, so it can also
  connect to an instance that is only reachable from it.
* **A different public address.** The server works out its own address from
  `DOMAIN`. If people reach it under another one, add `MCP_SERVER_URL` to `.env`
  with the public address, without the `/mcp` at the end, such as
  `https://thrive.example.net`.

### Backups

WIP

### Reliability

The current setup will be resilient against machine restarts, service failures,
etc. With a typical dedicated server or VPS setup this should get you to a cool
`3 nines`of availability (or ±8 hours a year of downtime). For self-hosting this
should be more than enough.

For any higher level of availability, you'll need to find a provider that offers
machines with a higher availability SLA. At this point, the typical
high-availabilty toolbox of multiple machines, replicated storage, etc. is not
available for the self-hosted version.

### Updating

To to a newer version of Thrive, run the following command:

```bash
docker compose pull
```

If there's new Docker images they will be pulled. You can then restart the
Thrive instance via:

```bash
sudo docker compose down
sudo docker compose up -d
sudo docker compose logs -f
```

Thrive is built in such a way that it will ensure there's a smooth update, and
allcomponents are updated and made compatible with the new version.

## The License

The source is public, under the
[Elastic License 2.0](https://github.com/get-thriving/thrive/blob/master/LICENSE),
but running an instance needs a **license**, which
covers one instance for up to five people. A new instance starts with a 30 day
trial. When there is no license in force, the instance becomes **read-only**:
everyone can still see and export their data, but nothing new can be added. A
license that has just ended gives a further 30 days of grace first, and a banner
tells people where the instance stands.

To buy one:

1. Open the **Buy a license** button on the [landing page](https://get-thriving.com),
   or the link on the **Admin → License** page of your instance, which opens
   the store in a new tab.
2. Enter who the license is for (it is shown on the License page) and pay on
   Stripe. There is no account to make: Stripe asks for an email address, and
   the license is sent there.
3. The page you land on after paying has your license as a **`.thrive-license`
   file** to download, and the same file arrives by email.
4. An admin opens **Admin → License** on the instance and chooses the file. It
   takes effect at once.

The subscription renews every year, and every renewal sends a new license file by
email, with a link to manage the subscription (change the card, cancel at the
end of the period) and these same instructions. Upload each one when it comes.
Uploading is how an instance learns of a renewal, as it never calls anyone: it
checks the license file against a public key, so it works with no internet.

To change the card or cancel at the end of the period, use **Manage your
subscription** on the same page: it takes you to Stripe, which asks for the
email you paid with and sends a link to it.

If you lose the file, open **I already bought one** in the store and enter the
email you paid with. If it belongs to an active subscription, the latest license
is sent to it again (the answer is the same whatever was typed, so the page
can't be used to find out who has bought one, and it can be asked for once every
ten minutes).

## Admins And Users

An instance can have more than one user, each with their own workspace and
their own data. One of them is the **admin**, and looks after the instance for
the others.

Signing up on an instance is **by invite only**, and there is one way in at a
time:

* **A new instance has no users**, so opening it asks you to set it up. The
  account you create there is the first one, and it is the admin. The login page
  offers **Set Up Instance** for as long as there are no users.
* **Once there is a user**, the set up page is closed for good, even if every
  account is closed later. The login page has no link to start a workspace, and
  the sign-up page is no longer there. The only way to get an account is an
  invite from an admin, which comes as a link (see below).

Signing in with Google or Apple is **not available on a self-hosted instance**.
Setting `AUTH_PROVIDER` for it makes no difference, and there are no Google or
Apple buttons. Everyone signs in with the email and password they signed up
with.

An admin can make other users admins (see below), but nobody can be demoted.
Only admins see the **Admin** entry in the account menu, which opens the Admin
pages. A narrow column lists the two places there are, and each opens beside it:

* **Users** lists everyone on the instance: their name, email, role, and when
  they joined. You're marked as _you_ in the list. Selecting someone shows their
  details, and none of them are editable. Under it are the invites you have
  made, with their status.
* **License** is where the license of the instance is managed: where it stands,
  who it is licensed to, how many seats are used, and every license that was
  uploaded. See below.

### Inviting someone

Select **Invite** on the Users page, and give the email address of the person
you'd like on the instance. You can also leave a note, which only admins see,
such as who they are. Select **Create**.

You get a page for the invite, with a link and a button to copy it. Send the
link to the person. It's yours to send, as Thrive doesn't email it. The link
opens a page that says you invited them, and asks for their name and a
password. It only works with the email address you invited, and the address is
already filled in.

An invite is good for 30 days. It has one of these statuses, which you can see in
the list and on the invite itself:

* **Pending**: the person can still sign up with it.
* **Used**: they signed up with it. The link doesn't work again.
* **Expired**: 30 days passed without it being used. Make a new one.
* **Revoked**: you took it back.

To take an invite back, open it and select **Revoke**. You'll be asked to
confirm. The link stops working at once, and can't be brought back: make a new
invite. You can't revoke one that was used or has expired. An address can only
have one pending invite, and an address that already has an account can't be
invited.

Anyone who has the link and the address can sign up, so take care where it
ends up. The link is hard to guess, but it isn't secret once you've sent it.

The link is built out of the address you gave the instance when you set it up
(`DOMAIN`, or `WEBUI_SERVER_URL` if you set that one). If it's wrong, that's the
place to fix it.

### Removing a user

Select the user in the Users list, and then **Remove**. You'll be asked to
confirm. Removing a user archives their account and their workspace, and they
won't be able to use Thrive again. It doesn't delete their data from the
database, which is how closing your own account from the Account page works too.
A removed user doesn't appear in the list any more.

There are two people you can't remove from here: yourself, and another admin.
Admins can't close their own account from the Account page either, so that the
instance is never left without anyone to look after it.

### Making a user an admin

Select the user in the Users list, and then **Make admin**. You'll be asked to
confirm. Admins see the Admin pages and can remove users, just as you can. Think
twice before doing it: there is no way back. An admin can't be demoted, removed,
or close their own account.

> None of this applies to the [hosted version](https://get-thriving.com), which
has no admin page.

## With A High-Level Hosting Service (Render, Vercel, Genezio, etc.)

WIP

## More Alternatives

Thrive is developed on MacOS with a suite of relatively cross-platform
technologies, and the hosted service runs on [render.com](https://render.com). If
you need more than the VPS setup, it's probably doable, but requires a bit of
extra elbowgrease. Contact us and we'll get it sorted.
