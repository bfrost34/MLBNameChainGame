#!/usr/bin/env python
# coding: utf-8

import streamlit as st
import pandas as pd
import random

CSV_PATH = "mlb_players_game_ready.csv"

class MLBNameChainGame:
    def __init__(self, csv_path, start_letter="A", difficulty="Easy"):
        self.df = pd.read_csv(csv_path)
        self.df["full_name_lower"] = self.df["full_name"].str.lower()
        self.used_players = set()
        self.required_letter = start_letter
        self.last_played = None
        self.strikes = 0
        self.game_over = False
        self.difficulty = difficulty  # "easy", "hard", "hardcore"

    def guess_count(self):
        return len(self.used_players)

    def _reset_letter(self):
        if self.difficulty == "Easy":
            return "A"
        else:
            return chr(random.randint(65, 90))  # Random A–Z

    def submit(self, name):
        if self.game_over:
            return False, "Strike Three! You're Out!"

        name_l = name.strip().lower()
        row = self.df[self.df["full_name_lower"] == name_l]

        # --- INVALID: Player not found ---
        if row.empty:
            return self._handle_strike("Player not found.")

        row = row.iloc[0]

        # --- INVALID: Already used ---
        if name_l in self.used_players:
            return self._handle_strike("Player already used.")

        # --- INVALID: Wrong starting letter ---
        if row["first_initial"].upper() != self.required_letter:
            return self._handle_strike(
                f"First name must start with '{self.required_letter}'."
            )

        # --- VALID GUESS ---
        self.used_players.add(name_l)
        self.last_played = row
        self.required_letter = row["last_initial"].upper()

        return True, (
            f"Accepted! Next player's FIRST name must start with "
            f"'{self.required_letter}'."
        )

    def _handle_strike(self, base_msg):
        # HARDCORE MODE → instant game over
        if self.difficulty == "Hardcore":
            self.game_over = True
            return False, f"{base_msg} You're Out!"

        # EASY / HARD MODE → normal strike system
        self.strikes += 1
        self.required_letter = self._reset_letter()

        if self.strikes >= 3:
            self.game_over = True
            return False, f"{base_msg} Strike Three! You're Out!"

        strike_words = {
            1: "Strike One!",
            2: "Strike Two!"
        }

        return False, f"{base_msg} {strike_words[self.strikes]}"

    def restart(self):
        self.used_players.clear()
        self.required_letter = "A"
        self.last_played = None
        self.strikes = 0
        self.game_over = False


# ---------------- STREAMLIT APP ----------------

st.set_page_config(page_title="MLB Name Game")
st.title("⚾ MLB Name Game")

# Difficulty selector
difficulty = st.radio(
    "Select difficulty",
    ["Easy", "Hard", "Hardcore"],
    horizontal=True
)

# Initialize game in session state
if "game" not in st.session_state:
    st.session_state.game = MLBNameChainGame(CSV_PATH, difficulty=difficulty)
else:
    # Update difficulty dynamically
    st.session_state.game.difficulty = difficulty

game = st.session_state.game

# ---- METRICS ----
col1, col2 = st.columns(2)
with col1:
    st.metric("Correct guesses", game.guess_count())
with col2:
    st.metric("Strikes", game.strikes if game.difficulty != "hardcore" else "1-Strike Mode")

# Game status message
if game.game_over:
    if game.difficulty == "Hardcore":
        st.error("You're Out!")
    else:
        st.error("Strike Three! You're Out!")
elif game.last_played is None:
    st.info("Start with a player whose FIRST name starts with 'A'")
else:
    st.info(
        f"Last: {game.last_played['full_name']} → "
        f"Next must start with '{game.required_letter}'"
    )

# ----------- ENTER-TO-SUBMIT FORM -----------
with st.form("player_form", clear_on_submit=True):
    player = st.text_input("Enter player full name", disabled=game.game_over)
    submitted = st.form_submit_button("Submit", disabled=game.game_over)

if submitted:
    ok, msg = game.submit(player)

    if ok:
        st.success(msg)
    else:
        st.error(msg)

    st.rerun()  # Always rerun so strikes + required letter update immediately

# Restart button
if st.button("Restart"):
    game.restart()
    st.rerun()
