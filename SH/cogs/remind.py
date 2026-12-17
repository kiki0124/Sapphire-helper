from __future__ import annotations

import discord
from discord.ext import commands, tasks
from utils import check_time_more_than, generate_random_id
import random
import asyncio
from discord import ui
from discord import app_commands
from datetime import timedelta
from time import perf_counter
import os
from dotenv import load_dotenv
from typing import TYPE_CHECKING
from discord.utils import snowflake_time

if TYPE_CHECKING:
    from main import SHBot
load_dotenv()

SOLVED_TAG_ID = int(os.getenv("SOLVED_TAG_ID"))
NOT_SOLVED_TAG_ID = int(os.getenv("NOT_SOLVED_TAG_ID"))
UNANSWERED_TAG_ID = int(os.getenv('UNANSWERED_TAG_ID'))
APPEAL_GG_TAG_ID = int(os.getenv("APPEAL_GG_TAG_ID"))

SUPPORT_CHANNEL_ID = int(os.getenv('SUPPORT_CHANNEL_ID'))
NEED_DEV_REVIEW_TAG_ID = int(os.getenv('NEED_DEV_REVIEW_TAG_ID'))
CUSTOM_BRANDING_TAG_ID = int(os.getenv("CUSTOM_BRANDING_TAG_ID"))
MODERATORS_ROLE_ID = int(os.getenv("MODERATORS_ROLE_ID"))
EXPERTS_ROLE_ID = int(os.getenv("EXPERTS_ROLE_ID"))
ALERTS_THREAD_ID = int(os.getenv("ALERTS_THREAD_ID"))
DEVELOPERS_ROLE_ID = int(os.getenv("DEVELOPERS_ROLE_ID"))


class CloseNowRow(ui.ActionRow):
    def __init__(self):
        super().__init__()
        self.is_owner: bool = False

    @ui.button(label="Issue Resolved", style=discord.ButtonStyle.green, custom_id="remind-close-now")
    async def on_close_now_click(self, interaction: discord.Interaction[SHBot], _: ui.Button):
        text_display: discord.TextDisplay = ui.LayoutView.from_message(interaction.message).find_item(10) # type: ignore
        new_view = discord.ui.LayoutView().add_item(ui.Container(ui.TextDisplay(f"~~{text_display.content}~~"), ui.Separator(), ui.TextDisplay(f"-# Closed by {interaction.user}")))
        await interaction.message.edit(view=new_view)

        solved = interaction.channel.parent.get_tag(SOLVED_TAG_ID)
        appeal = interaction.channel.parent.get_tag(APPEAL_GG_TAG_ID)
        cb = interaction.channel.parent.get_tag(CUSTOM_BRANDING_TAG_ID)
        tags = [solved]
        if appeal in interaction.channel.applied_tags:
            tags.append(appeal)
        if cb in interaction.channel.applied_tags:
            tags.append(cb)

        action_id = generate_random_id()

        await interaction.client.send_log(ALERTS_THREAD_ID, action_id=action_id, post_mention=interaction.channel.mention, tags=tags, context=f"Close now button clicked")
        await interaction.channel.edit(archived=True, applied_tags=tags, reason=f"ID: {action_id}. {interaction.user.name} Clicked close now button")
        interaction.client.clear_from_global_cache(interaction.channel_id)


    @ui.button(label="Still need help", style=discord.ButtonStyle.red, custom_id="remind-cancel")
    async def on_cancel_click(self, interaction: discord.Interaction[SHBot], _: ui.Button):
        text_display: discord.TextDisplay = ui.LayoutView.from_message(interaction.message).find_item(10) # type: ignore
        footer = f"-# Cancelled by {interaction.user}"
        if SOLVED_TAG_ID in interaction.channel._applied_tags:
            new_tags: list[discord.ForumTag] = [interaction.channel.parent.get_tag(NOT_SOLVED_TAG_ID)] # type: ignore
            await interaction.channel.edit(applied_tags=new_tags)
            await interaction.client.send_log(ALERTS_THREAD_ID, action_id=generate_random_id(),
                                              post_mention=interaction.channel.mention, tags=new_tags,
                                              context="Post unsolved, still need help button clicked")
        new_view = discord.ui.LayoutView().add_item(ui.Container(ui.TextDisplay(f"~~{text_display.content}~~"), ui.Separator(), ui.TextDisplay(footer)))
        await interaction.response.edit_message(view=new_view)
        interaction.client.remove_from_inactive_posts(interaction.channel_id)

        if self.is_owner:
            description = f"Heya {interaction.user.mention}, please send a message here explaining what you still need help with."
            footer = f"-# When the issue is resolved, you may use </solved:{await interaction.client.get_solved_id()}> to mark it as solved."
            view = ui.LayoutView().add_item(ui.Container(ui.TextDisplay(description), ui.Separator(), ui.TextDisplay(footer)))
            await interaction.message.reply(view=view)
        else:
            interaction.client.remove_post_from_reminded(interaction.channel_id)

    async def interaction_check(self, interaction: discord.Interaction[SHBot]) -> bool:
        self.is_owner = interaction.user.id == interaction.client.get_post_owner_id(interaction.channel)
        if not (interaction.user.get_role(EXPERTS_ROLE_ID) or interaction.user.get_role(MODERATORS_ROLE_ID) or interaction.user.get_role(DEVELOPERS_ROLE_ID) or self.is_owner):
            await interaction.response.send_message(content="Only Moderators, Community Experts, Developers and the post creator can use this.", ephemeral=True)
            return False
        return True


class CloseNowView(ui.LayoutView):
    def __init__(self, post_author: int = 0, *, time_ago: str = "..."):
        super().__init__(timeout=None)

        greetings = ("Hi", "Hey", "Hello", "Hi there")
        textdisplay = ui.TextDisplay(
            f"{random.choice(greetings)} <@{post_author}>, it seems like your last message was sent more than {time_ago} ago.\nIf we don't hear back from you we'll assume the issue is resolved and mark your post as solved.",
                                    id=10)
        self.confirm_close_buttons = CloseNowRow()
        self.container = ui.Container()

        self.container.add_item(textdisplay)
        self.container.add_item(discord.ui.Separator())
        self.container.add_item(self.confirm_close_buttons)
        self.add_item(self.container)


class Reminders(commands.Cog):
    def __init__(self, bot: SHBot):
        self.bot = bot

        # stores the post ids fetched in reminders_loop 'active_threads'
        # used for debugging purposes
        self.last_fetched_threads: list[int] = []

    def reminders_filter(self, thread: discord.Thread | app_commands.AppCommandThread, *, tags: list[int]):
        """  
        Filter function for posts in reminder system, returns true if all of the following criteria are met:
        * Not locked, not archived
        * Doesn't have tags in tags
        * Is in #support (parent_id==SUPPORT_CHANNEL_ID)
        """
        if thread.parent_id != SUPPORT_CHANNEL_ID or any(tag_id in thread._applied_tags for tag_id in tags):
            return False

        archived = not thread.archived
        locked = not thread.locked
        return archived and locked

    @commands.Cog.listener("on_ready")
    async def add_persistent_view(self):
        self.bot.add_view(CloseNowView())

    async def cog_load(self):
        # Check that the bot was recently started (i.e inactive_posts would be cleared from cache)
        # And that inactive_posts is empty
        if ((perf_counter() - self.bot.uptime) <= 5) and not self.bot.inactive_posts:
            await self.restore_inactive_and_reminded_posts()
        self.reminders_loop.start()

    async def cog_unload(self):
        self.reminders_loop.cancel()

    async def restore_inactive_and_reminded_posts(self):
        """
        Restores inactive_posts that were cleared from cache
        when the bot was completely restarted.
        """
        suport_channel = self.bot.get_channel(SUPPORT_CHANNEL_ID) or await self.bot.fetch_channel(SUPPORT_CHANNEL_ID)

        for post in await suport_channel.guild.active_threads():
            if all(post.id in cache for cache in (self.bot.inactive_posts, self.bot.reminded_posts)) or post.last_message_id is None:
                continue

            # posts must at least be a day old for a reminder to be sent!
            if not check_time_more_than(snowflake_time(post.id).timestamp(), timedelta(days=1)):
                continue

            if (
                (not self.reminders_filter(post, tags=[SOLVED_TAG_ID, NEED_DEV_REVIEW_TAG_ID, UNANSWERED_TAG_ID])) or 
                    self.bot.user.id not in [member.id for member in post.members]
                ):
                continue

            try:
                last_message = post.last_message or await post.fetch_message(post.last_message_id)
            except discord.HTTPException:
                continue
            
            if last_message.author.id != self.bot.user.id or not last_message.flags.components_v2:
                continue

            for component in last_message.components:
                if not isinstance(component, discord.Container):
                    continue
                for child in component.children:
                    if isinstance(child, discord.TextDisplay) and "it seems like your last message was sent more than" in child.content:
                        self.bot.add_to_reminder_caches(post.id, message_id=last_message.id)
                        break

    def get_reminder_next_iteration(self) -> str:
        """
        Returns (in formatted str) of the next iteration
        Or 'None' if there is no next iteration.
        """
        if self.reminders_loop.next_iteration:
            return discord.utils.format_dt(self.reminders_loop.next_iteration)
        return "`None`"


    def remove_from_global_caches(self, post_id: int) -> None:
        """
        Helper function that removes the post from self.bot.rtdr_posts and self.bot.inactive_posts
        """
        self.bot.remove_from_inactive_posts(post_id)
        self.bot.remove_post_from_rtdr(post_id)
        

    @tasks.loop(hours=1)
    async def reminders_loop(self):
        """
        This task consists of 3 'loops':
        - close_abandoned_posts
        - check_for_inactive_posts
        - close_inactive_posts
        """

        log_start_content = (f"Reminders loop **starting**",
                            f"- Current iteration: `{self.reminders_loop.current_loop}`",
                            f"- Next iteration: {self.get_reminder_next_iteration()}")
        start_log_msg = await self.bot.send_log(ALERTS_THREAD_ID, content="\n".join(log_start_content), wait=True)

        await self.close_inactive_posts()
        support_channel = self.bot.get_channel(SUPPORT_CHANNEL_ID)
        if not support_channel:
            return

        posts = await support_channel.guild.active_threads()
        self.last_fetched_threads.clear()
        self.last_fetched_threads.extend(post.id for post in posts if post.parent_id == SUPPORT_CHANNEL_ID)

        if posts:
            await self.close_abandoned_posts(posts)
            await self.check_for_inactive_posts(posts)


        log_end_content = (f"Reminders loop **complete** ({start_log_msg.jump_url})",
                            f"- Current iteration: `{self.reminders_loop.current_loop}`",
                            f"- Next iteration: {self.get_reminder_next_iteration()}",
                            f"- Active Posts in Support: `{len(self.last_fetched_threads)}`",
                            f"- Posts checked for reminders: `{len(posts)}`")

        await self.bot.send_log(ALERTS_THREAD_ID, content="\n".join(log_end_content))

    def filter_and_get_post_owner_ids(self, posts: list[discord.Thread]) -> list[int]:
        """
        Remove posts that are:
            - Not from support
            - Locked
            - Have solved or NDR tag

        Finally, it returns a list of owner ids
        """
        user_ids: list[int] = []
        for i in range(len(posts) - 1, -1, -1): # we need to do this so that we don't modify the rest of the list when we remove a post
            post = posts[i]
            if not self.reminders_filter(post, tags=[SOLVED_TAG_ID, NEED_DEV_REVIEW_TAG_ID]):
                del posts[i]
                continue

            owner_id = self.bot.get_post_owner_id(post)
            if owner_id != 0:
                user_ids.append(owner_id)
        return user_ids

    async def close_abandoned_posts(self, posts: list[discord.Thread]):
        support = self.bot.get_channel(SUPPORT_CHANNEL_ID)
        if not support:
            return

        owner_ids = self.filter_and_get_post_owner_ids(posts)
        if not owner_ids:
            return
        # owner ids of which are still in the server
        valid_owner_ids = {m.id for m in await support.guild.query_members(user_ids=owner_ids)}

        for i in range(len(posts) - 1, -1, -1): # we need to do this so that we don't modify the rest of the list when we remove a post
            post = posts[i]

            owner_id = self.bot.get_post_owner_id(post)
            if owner_id in valid_owner_ids:
                continue

            tags = [support.get_tag(SOLVED_TAG_ID)]
            cb = support.get_tag(CUSTOM_BRANDING_TAG_ID)
            appeal = support.get_tag(APPEAL_GG_TAG_ID)
            if CUSTOM_BRANDING_TAG_ID in post._applied_tags:
                tags.append(cb)
            if APPEAL_GG_TAG_ID in post._applied_tags:
                tags.append(appeal)
            action_id = generate_random_id()
            await post.send("This post was automatically marked as **Solved** because the post creator left the server.")
            await post.edit(archived=True, reason=f"ID: {action_id}. Post creator left the server, auto close post", applied_tags=tags)
            await self.bot.send_log(ALERTS_THREAD_ID, action_id=action_id, post_mention=post.mention, tags=tags, context="Post creator left the server")
            del posts[i] # remove from the post so that check_for_inactive_posts won't need to check for it
            self.bot.clear_from_global_cache(post.id)

    async def check_for_inactive_posts(self, posts: list[discord.Thread]):
        for post in posts:
            if not post.last_message_id: # no message was ever sent?? This should realistically never happen for threads
                continue

            last_msg_timestamp = snowflake_time(post.last_message_id).timestamp()
            more_than_day = check_time_more_than(last_msg_timestamp,
                                                timedelta(days=1)) # Check time before making any further API/DB calls

            # filter_and_get_post_owner_ids (called in close_abandoned_posts) already checks the filters, except UNANSWERED_TAG_ID
            # ensure no reminders are already sent
            if not more_than_day or any(post.id in cache for cache in (self.bot.reminded_posts, self.bot.inactive_posts)) or UNANSWERED_TAG_ID in post._applied_tags:
                continue

            post_author_id = self.bot.get_post_owner_id(post)
            
            # If the last message > 3d, we send the reminder regardless of other requirements
            if check_time_more_than(last_msg_timestamp, timedelta(days=3)):
                view = CloseNowView(post_author_id, time_ago="3 days")
                view.stop()

                msg = await post.send(view=view)
                self.bot.add_to_reminder_caches(post.id, message_id=msg.id)
                continue

            # from here on, we already know last_message is (> 1d ago) but (< 3d ago)
            try:
                last_message: discord.Message = post.last_message or await post.fetch_message(post.last_message_id)
            except discord.NotFound:
                continue
            else:
                # skip if the last message is the message author themselves
                if last_message.author.id == post_author_id:
                    continue

            view = CloseNowView(post_author_id, time_ago="24 hours")
            view.stop()

            msg = await post.send(view=view)
            self.bot.add_to_reminder_caches(post.id, message_id=msg.id)
            
    @commands.Cog.listener('on_message')
    async def remove_inactive_post(self, message: discord.Message):
        if message.author.id == self.bot.user.id:
            return
        
        if isinstance(message.channel, discord.Thread) and message.channel.parent_id == SUPPORT_CHANNEL_ID:
            if any(tag in message.channel._applied_tags for tag in (SOLVED_TAG_ID, NEED_DEV_REVIEW_TAG_ID)):
                return
            owner_id = self.bot.get_post_owner_id(message.channel)
            is_owner = message.author.id == owner_id
            if is_owner:
                self.bot.remove_from_inactive_posts(message.channel.id)
            else:
                self.bot.remove_post_from_reminded(message.channel.id)


    async def edit_reminder_message(self, message: discord.Message) -> None:
        view = ui.LayoutView.from_message(message)
        for children in view.walk_children():
            if isinstance(children, ui.TextDisplay):
                children.content = f"~~{children.content}~~\n\n**Auto closed after inactivity, use </unsolve:{await self.bot.get_unsolve_id()}> to re-open post.**"
            elif isinstance(children, ui.Button):
                children.disabled = True
        await message.edit(view=view)


    async def get_or_fetch_message(self, post_id: int, message_id: int) -> discord.Message | None:
        """
        Fetching will suppress discord.NotFound and return ``None``.
        """
        for elem in reversed(self.bot._connection._messages): # type: ignore
            if elem.id == message_id:
                return elem

        post = self.bot.get_partial_messageable(post_id)
        try:
            return await post.fetch_message(message_id)
        except discord.NotFound:
            pass


    async def close_inactive_posts(self):
        for post_id, msg_id in tuple(self.bot.inactive_posts.items()): # tuple to avoid modifying while iterating through the dictionary
            # only close posts that have been inactive for > 1 day
            if not check_time_more_than(snowflake_time(msg_id).timestamp(), timedelta(days=1)):
                continue

            try:
                post: discord.Thread = self.bot.get_channel(post_id) or await self.bot.fetch_channel(post_id) # type: ignore
            except discord.NotFound:
                self.bot.clear_from_global_cache(post_id)
                continue

            if NEED_DEV_REVIEW_TAG_ID not in post._applied_tags:
                applied_tags = post.applied_tags
                tags = [post.parent.get_tag(SOLVED_TAG_ID)]
                cb = post.parent.get_tag(CUSTOM_BRANDING_TAG_ID)
                appeal = post.parent.get_tag(APPEAL_GG_TAG_ID)
                if cb in applied_tags: 
                    tags.append(cb)
                if appeal in post.applied_tags:
                    tags.append(appeal)
                action_id = generate_random_id()

                message = await self.get_or_fetch_message(post_id, msg_id)
                if message is not None:
                    await self.edit_reminder_message(message)
                try:
                    await post.edit(archived=True, 
                                    reason=f"ID: {action_id}. Post inactive for too long.", 
                                    applied_tags=tags) # type: ignore
                except discord.HTTPException:
                    continue
                await self.bot.send_log(ALERTS_THREAD_ID, action_id=action_id, 
                                        post_mention=post.mention, tags=tags, 
                                        context=f"Close inactive post")
                self.bot.clear_from_global_cache(post_id)


    @reminders_loop.before_loop
    async def reminders_loop_before_loop(self):
        await self.bot.wait_until_ready() # only start the loop when the bot's cache is ready

    @reminders_loop.error
    async def reminders_loop_error(self, error: BaseException):
        await self.bot.send_unhandled_error(error, task=self.reminders_loop)


    reminders_cmd_group = app_commands.Group(name="reminders", description="Commands related to reminders")

    @reminders_cmd_group.command(name="debug", description="Get debug information about reminders")
    @app_commands.describe(post="The post to check whether it was last fetched by the reminders loop")
    @app_commands.checks.has_any_role(MODERATORS_ROLE_ID, EXPERTS_ROLE_ID, DEVELOPERS_ROLE_ID)
    async def reminders_debug(self, interaction: discord.Interaction, post: app_commands.AppCommandThread | None = None):
        container = ui.Container(ui.TextDisplay("### Reminders Debug Info"), ui.Separator())

        description = (f"- Is running: `{self.reminders_loop.is_running()}`",
                       f"- Failed: `{self.reminders_loop.failed()}`",
                       f"- No. of times executed: `{self.reminders_loop.current_loop}`",
                       f"- Next iteration: {self.get_reminder_next_iteration()}")
        container.add_item(ui.TextDisplay("\n".join(description)))
        container.add_item(ui.Separator())
        if post is not None:
            container.add_item(ui.TextDisplay(f"- Post in last feched: `{post.id in self.last_fetched_threads}`\n- Last feched: `{len(self.last_fetched_threads)}`"))
        else:
            container.add_item(ui.TextDisplay(f"- Last fetched: `{len(self.last_fetched_threads)}`"))

        async def view_last_feched(i: discord.Interaction):
            await i.response.send_message(f"```py\n{self.last_fetched_threads}```"[0:2000], ephemeral=True)
        button = ui.Button(label="View Last Fetched")
        button.callback = view_last_feched
        container.add_item(ui.ActionRow(button))
        await interaction.response.send_message(view=ui.LayoutView().add_item(container), ephemeral=True)


    @reminders_cmd_group.command(name="simulate", description="Simulate sending the reminder if the criterias are met")
    @app_commands.describe(post="The post to simulate on")
    @app_commands.checks.has_any_role(MODERATORS_ROLE_ID, EXPERTS_ROLE_ID, DEVELOPERS_ROLE_ID)
    async def reminders_simulate(self, interaction: discord.Interaction, post: app_commands.AppCommandThread):
        await interaction.response.defer(ephemeral=True)

        # check_for_inactive_posts no longer checks for SOLVED_TAG_ID & NEED_DEV_REVIEW_TAG_ID as part of an optimisation
        if self.reminders_filter(post, tags=[SOLVED_TAG_ID, NEED_DEV_REVIEW_TAG_ID]):
            await interaction.followup.send(f"Sleeping for 5 seconds to prevent clashes with reminders...")
            await asyncio.sleep(5)

            await self.check_for_inactive_posts([interaction.guild.get_thread(post.id) or await post.fetch()])

        await interaction.followup.send(f"Simulation complete for {post.mention}!", ephemeral=True)


    @reminders_cmd_group.command(name="restore_reminder_caches", description="Manually restore inactive_posts and reminded_posts")
    @app_commands.checks.has_any_role(MODERATORS_ROLE_ID, EXPERTS_ROLE_ID, DEVELOPERS_ROLE_ID)
    async def reminders_restore_reminder_caches_cmd(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        await self.restore_inactive_and_reminded_posts()
        await interaction.followup.send(f"Success! Use `/debug global_cache` to check all current caches.", ephemeral=True)

async def setup(bot: SHBot):
    await bot.add_cog(Reminders(bot))