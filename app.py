
# import json
# import streamlit as st
# import pandas as pd
# import db

# db.init_db()
# st.set_page_config(page_title="Cricket Score Recorder", page_icon="🏏", layout="wide")

# def rr(runs, balls):
#     return round(runs / (balls/6) ,2) if balls>0 else 0.0

# def balls_to_overs(balls):
#     return f"{balls//6}.{balls%6}"

# def render_scoreboard(inn, match):
#     c1, c2, c3, c4, c5, c6 = st.columns(6)
#     c1.metric("Batting", inn["batting_team"])
#     c2.metric("Bowling", inn["bowling_team"])
#     c3.metric("Score", f"{inn['total_runs']}/{inn['wickets']}")
#     c4.metric("Overs", balls_to_overs(inn["balls"]))
#     c5.metric("Run Rate", rr(inn['total_runs'], inn['balls']))

#     if inn["number"] == 2 and inn.get("target") is not None:
#         need = max(0, inn["target"] - inn["total_runs"])
#         balls_left = match["total_overs"] * 6 - inn["balls"]

#         # ✅ If already won
#         if need <= 0:
#             c6.metric("Result", "🏆 Won")
#             st.success(f"🏆 {inn['batting_team']} won by {10 - inn['wickets']} wickets.")
#         else:
#             req_rr = round((need / (balls_left / 6)) if balls_left > 0 else 0, 2)
#             c6.metric("Target / Req RR", f"{inn['target']} / {req_rr}")
#             st.info(f"🔔 Chase: {inn['batting_team']} need {need} in {balls_left} balls.")
#     else:
#         c6.metric("Match", match["name"])


# def render_buttons(innings_id, match):
#     import db
#     st.markdown("### Select Event")

#     # Get the current innings once at the start
#     current_inn = db.get_innings_by_id(innings_id)
#     if current_inn and current_inn.get("completed_at"):
#         st.info("Innings already completed.")
#         return

#     rows = [
#         [("0","0"), ("1","1"), ("2","2"), ("3","3"), ("4","4")],
#         [("6","6"), ("W","W"), ("W+1","W+1"), ("Wide","Wide"), ("NoBall","NoBall")]
#     ]

#     for row in rows:
#         cols = st.columns(len(row))
#         for i, (label, ev) in enumerate(row):
#             # Give each button a unique key tied to the innings to avoid widget clashes
#             if cols[i].button(label, use_container_width=True, key=f"ev_{innings_id}_{label}"):
#                 try:
#                     # Record the delivery
#                     db.record_delivery(innings_id, match["total_overs"], ev)

#                     # Re-fetch the updated innings AFTER the ball
#                     updated_inn = db.get_innings_by_id(innings_id)

#                     # If it's the chase innings and target is met, auto-complete and declare result
#                     if (
#                         updated_inn["number"] == 2
#                         and updated_inn.get("target") is not None
#                         and updated_inn["total_runs"] >= updated_inn["target"]
#                     ):
#                         db.complete_innings(updated_inn["id"])
#                         db.set_match_status(match["id"], "completed")
#                         st.success(f"🏆 {updated_inn['batting_team']} won by {10 - updated_inn['wickets']} wickets.")
#                         st.rerun()

#                     # Otherwise just refresh the UI
#                     st.rerun()

#                 except Exception as e:
#                     st.error(str(e))

#     st.divider()
#     cc1, cc2 = st.columns(2)
#     if cc1.button("⟲ Undo last ball", use_container_width=True, key=f"undo_{innings_id}"):
#         ok = db.undo_last_delivery(innings_id)
#         if not ok:
#             st.warning("Nothing to undo.")
#         st.rerun()

#     if cc2.button("✓ End Innings", type="primary", use_container_width=True, key=f"end_{innings_id}"):
#         db.complete_innings(innings_id)
#         st.success("Innings completed.")
#         st.rerun()


# def render_ball_by_ball(inn):
#     st.markdown("### Ball-by-ball Log")
#     deliveries = db.list_deliveries(inn["id"])
#     if not deliveries:
#         st.info("No deliveries yet.")
#         return
#     df = pd.DataFrame(deliveries)[["over_number","ball_in_over","event","runs","is_legal","wicket","created_at"]]
#     df.columns = ["Over","Ball","Event","Runs","Legal","Wkt","Time"]
#     st.dataframe(df, use_container_width=True, hide_index=True)

# def render_over_summary(inn):
#     st.markdown("### Over Summary")
#     rows = db.compute_over_summaries(inn["id"])
#     if not rows:
#         st.info("No overs yet.")
#         return
#     df = pd.DataFrame(rows)
#     st.dataframe(df, use_container_width=True, hide_index=True)

# def render_match_summary(match):
#     st.header("Match Summary & Analytics")
#     inn1 = db.get_innings(match["id"], 1)
#     inn2 = db.get_innings(match["id"], 2)
#     if inn1:
#         st.subheader(f"Innings 1: {inn1['batting_team']}")
#         render_scoreboard(inn1, match)
#         render_over_summary(inn1)
#         render_ball_by_ball(inn1)
#         st.divider()
#     if inn2:
#         st.subheader(f"Innings 2: {inn2['batting_team']} (Chase)")
#         render_scoreboard(inn2, match)
#         render_over_summary(inn2)
#         render_ball_by_ball(inn2)
#     if inn1 and inn1.get("completed_at") and inn2 and inn2.get("completed_at"):
#         if inn2["total_runs"] >= inn2["target"]:
#             st.success(f"🏆 {inn2['batting_team']} won by {10 - inn2['wickets']} wickets.")
#         else:
#             margin = inn2["target"] - 1 - inn2["total_runs"]
#             st.success(f"🏆 {inn1['batting_team']} won by {margin} runs.")
#     elif inn1 and inn1.get("completed_at") and (not inn2 or not inn2.get("completed_at")):
#         st.info("Match in progress: Innings 2 not completed.")

# with st.sidebar:
#     st.title("🏏 Cricket Score Recorder")
#     st.caption("Manage matiches, record balls, and view analytics.")
#     with st.expander("➕ New Match", expanded=True):
#         total_overs = st.number_input("Total Overs per side", min_value=1, max_value=50, value=10, step=1)
#         team_a = st.text_input("Team A", value="Team A")
#         team_b = st.text_input("Team B", value="Team B")
#         common = st.toggle("Common players for both teams?", value=False)
#         team_a_players = st.text_area("Team A players (comma separated)", value="")
#         team_b_players = st.text_area("Team B players (comma separated)", value="")
#         if st.button("Create Match", type="primary", use_container_width=True):
#             name = f"Match-{len(db.list_matches())+1}"
#             ma = db.create_match(
#                 name=name,
#                 total_overs=int(total_overs),
#                 team_a=team_a.strip() or "Team A",
#                 team_b=team_b.strip() or "Team B",
#                 team_a_players=json.dumps([p.strip() for p in team_a_players.split(",") if p.strip()]) if team_a_players else None,
#                 team_b_players=json.dumps([p.strip() for p in team_b_players.split(",") if p.strip()]) if team_b_players else None,
#                 common_players=common
#             )
#             db.set_match_status(ma, "in_progress")
#             st.success(f"Created {name}")
#             st.rerun()
#     matches = db.list_matches()
#     match_names = [f"{m['name']} • {m['team_a']} vs {m['team_b']} • {m['status']}" for m in matches]
#     selected = st.selectbox("Select Match", options=["(Create or select a match)"] + match_names)
#     selected_match = None
#     if selected != "(Create or select a match)":
#         idx = match_names.index(selected)
#         selected_match = matches[idx]

# st.title("Cricket Score Recorder")
# if not selected_match:
#     st.info("Create or select a match from the sidebar to begin.")
#     st.stop()

# match = db.get_match(selected_match["id"])
# st.subheader(f"{match['name']}: {match['team_a']} vs {match['team_b']}  •  Overs: {match['total_overs']}")

# inn1 = db.get_innings(match["id"], 1)
# inn2 = db.get_innings(match["id"], 2)

# if not inn1:
#     st.warning("Innings 1 not started.")
#     if st.button("Start Innings 1", type="primary"):
#         innings_id = db.start_innings(match["id"], 1, batting_team=match["team_a"], bowling_team=match["team_b"])
#         st.rerun()
#     st.stop()

# inn1 = db.get_innings(match["id"], 1)
# st.markdown("## Innings 1")
# render_scoreboard(inn1, match)

# if not inn1.get("completed_at"):
#     render_buttons(inn1["id"], match)
#     st.divider()
#     render_over_summary(inn1)
#     render_ball_by_ball(inn1)
# else:
#     st.success("Innings 1 completed.")

# if inn1.get("completed_at") and not inn2:
#     target = inn1["total_runs"] + 1
#     st.info(f"Set up Innings 2. Target is {target}.")
#     if st.button("Start Innings 2", type="primary"):
#         innings2_id = db.start_innings(match["id"], 2, batting_team=match["team_b"], bowling_team=match["team_a"], target=target)
#         st.rerun()

# if inn2 := db.get_innings(match["id"], 2):
#     st.markdown("## Innings 2 (Chase)")
#     render_scoreboard(inn2, match)
#     if not inn2.get("completed_at"):
#         render_buttons(inn2["id"], match)
#         st.divider()
#         render_over_summary(inn2)
#         render_ball_by_ball(inn2)
#     else:
#         st.success("Innings 2 completed.")
#         db.set_match_status(match["id"], "completed")

# with st.expander("📊 Match Summary & Analytics", expanded=True):
#     render_match_summary(match)


import json
import streamlit as st
import pandas as pd
import db
import logging

db.init_db()
st.set_page_config(page_title="Cricket Score Recorder", page_icon="🏏", layout="wide")


def rr(runs, balls):
    return round(runs / (balls / 6), 2) if balls > 0 else 0.0


def balls_to_overs(balls):
    return f"{balls // 6}.{balls % 6}"


def render_scoreboard(inn, match):
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Batting", inn["batting_team"])
    c2.metric("Bowling", inn["bowling_team"])
    c3.metric("Score", f"{inn['total_runs']}/{inn['wickets']}")
    c4.metric("Overs", balls_to_overs(inn["balls"]))
    c5.metric("Run Rate", rr(inn['total_runs'], inn['balls']))

    if inn["number"] == 2 and inn.get("target") is not None:
        need = max(0, inn["target"] - inn["total_runs"])
        balls_left = match["total_overs"] * 6 - inn["balls"]

        if need <= 0:
            c6.metric("Result", "🏆 Won")
            st.success(f"🏆 {inn['batting_team']} won by {10 - inn['wickets']} wickets.")
        else:
            req_rr = round((need / (balls_left / 6)) if balls_left > 0 else 0, 2)
            c6.metric("Target / Req RR", f"{inn['target']} / {req_rr}")
            st.info(f"🔔 Chase: {inn['batting_team']} need {need} in {balls_left} balls.")
    else:
        c6.metric("Match", match["name"])


def render_buttons(innings_id, match):
    import db
    st.markdown("### Select Event")

    current_inn = db.get_innings_by_id(innings_id)
    if current_inn and current_inn.get("completed_at"):
        st.info("Innings already completed.")
        return

    rows = [
        [("0", "0"), ("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        [("6", "6"), ("W", "W"), ("W+1", "W+1"), ("Wide", "Wide"), ("NoBall", "NoBall")]
    ]

    for row in rows:
        cols = st.columns(len(row))
        for i, (label, ev) in enumerate(row):
            if cols[i].button(label, use_container_width=True, key=f"ev_{innings_id}_{label}"):
                try:
                    db.record_delivery(innings_id, match["total_overs"], ev)
                    updated_inn = db.get_innings_by_id(innings_id)

                    if (
                        updated_inn["number"] == 2
                        and updated_inn.get("target") is not None
                        and updated_inn["total_runs"] >= updated_inn["target"]
                    ):
                        db.complete_innings(updated_inn["id"])
                        db.set_match_status(match["id"], "completed")
                        st.success(f"🏆 {updated_inn['batting_team']} won by {10 - updated_inn['wickets']} wickets.")
                        st.rerun()

                    st.rerun()

                except Exception as e:
                    st.error(str(e))

    st.divider()
    cc1, cc2 = st.columns(2)
    if cc1.button("⟲ Undo last ball", use_container_width=True, key=f"undo_{innings_id}"):
        ok = db.undo_last_delivery(innings_id)
        if not ok:
            st.warning("Nothing to undo.")
        st.rerun()

    if cc2.button("✓ End Innings", type="primary", use_container_width=True, key=f"end_{innings_id}"):
        db.complete_innings(innings_id)
        st.success("Innings completed.")
        st.rerun()


def render_ball_by_ball(inn):
    st.markdown("### Ball-by-ball Log")
    deliveries = db.list_deliveries(inn["id"])
    if not deliveries:
        st.info("No deliveries yet.")
        return
    df = pd.DataFrame(deliveries)[
        ["over_number", "ball_in_over", "event", "runs", "is_legal", "wicket", "created_at"]
    ]
    df.columns = ["Over", "Ball", "Event", "Runs", "Legal", "Wkt", "Time"]
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_match_summary(match):
    st.header("Match Summary & Analytics")
    inn1 = db.get_innings(match["id"], 1)
    inn2 = db.get_innings(match["id"], 2)
    if inn1:
        st.subheader(f"Innings 1: {inn1['batting_team']}")
        render_scoreboard(inn1, match)
        render_ball_by_ball(inn1)
        st.divider()
    if inn2:
        st.subheader(f"Innings 2: {inn2['batting_team']} (Chase)")
        render_scoreboard(inn2, match)
        render_ball_by_ball(inn2)
    if inn1 and inn1.get("completed_at") and inn2 and inn2.get("completed_at"):
        if inn2["total_runs"] >= inn2["target"]:
            st.success(f"🏆 {inn2['batting_team']} won by {10 - inn2['wickets']} wickets.")
        else:
            margin = inn2["target"] - 1 - inn2["total_runs"]
            st.success(f"🏆 {inn1['batting_team']} won by {margin} runs.")
    elif inn1 and inn1.get("completed_at") and (not inn2 or not inn2.get("completed_at")):
        st.info("Match in progress: Innings 2 not completed.")


with st.sidebar:
    st.title("🏏 Cricket Score Recorder")
    logging.info("App Started......")
    st.caption("Manage matches, record balls, and view analytics.")
    with st.expander("➕ New Match", expanded=True):
        total_overs = st.number_input("Total Overs per side", min_value=1, max_value=50, value=10, step=1)
        team_a = st.text_input("Team A", value="Team A")
        team_b = st.text_input("Team B", value="Team B")
        common = st.toggle("Common players for both teams?", value=False)
        team_a_players = st.text_area("Team A players (comma separated)", value="")
        team_b_players = st.text_area("Team B players (comma separated)", value="")
        if st.button("Create Match", type="primary", use_container_width=True):
            name = f"Match-{len(db.list_matches())+1}"
            ma = db.create_match(
                name=name,
                total_overs=int(total_overs),
                team_a=team_a.strip() or "Team A",
                team_b=team_b.strip() or "Team B",
                team_a_players=json.dumps(
                    [p.strip() for p in team_a_players.split(",") if p.strip()]
                ) if team_a_players else None,
                team_b_players=json.dumps(
                    [p.strip() for p in team_b_players.split(",") if p.strip()]
                ) if team_b_players else None,
                common_players=common
            )
            db.set_match_status(ma, "in_progress")
            st.success(f"Created {name}")
            st.rerun()
    matches = db.list_matches()
    match_names = [f"{m['name']} • {m['team_a']} vs {m['team_b']} • {m['status']}" for m in matches]
    selected = st.selectbox("Select Match", options=["(Create or select a match)"] + match_names)
    selected_match = None
    if selected != "(Create or select a match)":
        idx = match_names.index(selected)
        selected_match = matches[idx]

st.title("Cricket Score Recorder")
if not selected_match:
    st.info("Create or select a match from the sidebar to begin.")
    st.stop()

match = db.get_match(selected_match["id"])
st.subheader(f"{match['name']}: {match['team_a']} vs {match['team_b']}  •  Overs: {match['total_overs']}")

inn1 = db.get_innings(match["id"], 1)
inn2 = db.get_innings(match["id"], 2)

if not inn1:
    st.warning("Innings 1 not started.")
    if st.button("Start Innings 1", type="primary"):
        db.start_innings(match["id"], 1, batting_team=match["team_a"], bowling_team=match["team_b"])
        st.rerun()
    st.stop()

inn1 = db.get_innings(match["id"], 1)
st.markdown("## Innings 1")
render_scoreboard(inn1, match)

if not inn1.get("completed_at"):
    render_buttons(inn1["id"], match)
    st.divider()
    render_ball_by_ball(inn1)
else:
    st.success("Innings 1 completed.")

if inn1.get("completed_at") and not inn2:
    target = inn1["total_runs"] + 1
    st.info(f"Set up Innings 2. Target is {target}.")
    if st.button("Start Innings 2", type="primary"):
        db.start_innings(match["id"], 2, batting_team=match["team_b"], bowling_team=match["team_a"], target=target)
        st.rerun()

if inn2 := db.get_innings(match["id"], 2):
    st.markdown("## Innings 2 (Chase)")
    render_scoreboard(inn2, match)
    if not inn2.get("completed_at"):
        render_buttons(inn2["id"], match)
        st.divider()
        render_ball_by_ball(inn2)
    else:
        st.success("Innings 2 completed.")
        db.set_match_status(match["id"], "completed")

with st.expander("📊 Match Summary & Analytics", expanded=True):
    render_match_summary(match)
