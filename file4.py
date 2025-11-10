import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Journal de Trading - BI Dashboard", layout="wide")

# =========================
# INITIALISATION DES DONNÉES
# =========================
if "trades" not in st.session_state:
    st.session_state.trades = pd.DataFrame(columns=[
        "Date", "Heure", "Actif", "Setup", "Direction", "Entrée", "Sortie", 
        "Résultat (pips/$)", "Pertinence", "Commentaire"
    ])

# =========================
# AJOUT D'UN NOUVEAU TRADE
# =========================
st.sidebar.header("🆕 Ajouter un Trade")

with st.sidebar.form("add_trade_form"):
    date = st.date_input("📅 Date")
    heure = st.time_input("⏰ Heure")
    actif = st.text_input("🎯 Actif", "XAUUSD")
    setup = st.text_input("🧩 Setup", "Break of Structure")
    direction = st.selectbox("📈 Direction", ["Achat", "Vente"])
    entree = st.number_input("💵 Entrée", step=0.01)
    sortie = st.number_input("💰 Sortie", step=0.01)
    resultat = sortie - entree if direction == "Achat" else entree - sortie
    pertinence = st.slider("⭐ Pertinence du setup (0-100)", 0, 100, 70)
    commentaire = st.text_area("🗒️ Commentaire", "Bonne opportunité")

    submitted = st.form_submit_button("Ajouter le trade ✅")

    if submitted:
        new_trade = pd.DataFrame([{
            "Date": date,
            "Heure": heure.strftime("%H:%M"),
            "Actif": actif,
            "Setup": setup,
            "Direction": direction,
            "Entrée": entree,
            "Sortie": sortie,
            "Résultat (pips/$)": resultat,
            "Pertinence": pertinence,
            "Commentaire": commentaire
        }])
        st.session_state.trades = pd.concat([st.session_state.trades, new_trade], ignore_index=True)
        st.success("✅ Nouveau trade ajouté avec succès !")

# =========================
# TABLEAU INTERACTIF (JOURNAL)
# =========================
st.write("✏️ **Journal des trades (modifiable)**")

if not st.session_state.trades.empty:
    edited_df = st.data_editor(
        st.session_state.trades,
        num_rows="dynamic",
        use_container_width=True,
        key="editor",
        hide_index=True
    )

    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        if st.button("💾 Sauvegarder les modifications"):
            st.session_state.trades = edited_df
            st.success("✅ Modifications sauvegardées !")

    with col2:
        if len(st.session_state.trades) > 0:
            trade_to_delete = st.number_input(
                "🗑️ Supprimer le trade n° (index)",
                min_value=1,
                max_value=len(st.session_state.trades),
                step=1,
                key="delete_index"
            )
            if st.button("❌ Confirmer la suppression"):
                idx = trade_to_delete - 1
                st.session_state.trades = st.session_state.trades.drop(st.session_state.trades.index[idx]).reset_index(drop=True)
                st.warning(f"Trade n°{trade_to_delete} supprimé avec succès.")

    with col3:
        if st.button("🧹 Réinitialiser le journal"):
            st.session_state.trades = pd.DataFrame(columns=st.session_state.trades.columns)
            st.error("⚠️ Journal réinitialisé.")

else:
    st.info("🕒 Aucun trade enregistré pour le moment.")

# =========================
# DASHBOARD BI SIMPLIFIÉ
# =========================
st.markdown("---")
st.header("📊 Tableau de Bord - Performance Simplifiée")

if not st.session_state.trades.empty:
    df = st.session_state.trades.copy()
    df["Résultat (pips/$)"] = pd.to_numeric(df["Résultat (pips/$)"], errors="coerce")
    df["Cumul"] = df["Résultat (pips/$)"].cumsum()

    # ===== STATISTIQUES CLÉS =====
    total_trades = len(df)
    gains = df[df["Résultat (pips/$)"] > 0]["Résultat (pips/$)"].sum()
    pertes = df[df["Résultat (pips/$)"] < 0]["Résultat (pips/$)"].sum()
    taux_reussite = (len(df[df["Résultat (pips/$)"] > 0]) / total_trades * 100) if total_trades > 0 else 0
    profit_total = df["Résultat (pips/$)"].sum()
    profit_moyen = df["Résultat (pips/$)"].mean()
    drawdown = df["Cumul"].max() - df["Cumul"].min() if len(df) > 1 else 0
    meilleur_setup = df.groupby("Setup")["Résultat (pips/$)"].mean().idxmax()

    # ===== AFFICHAGE DES CARTES =====
    st.subheader("📈 Statistiques Clés")
    colA, colB, colC, colD, colE, colF = st.columns(6)
    colA.metric("📊 Total Trades", total_trades)
    colB.metric("✅ Taux de Réussite", f"{taux_reussite:.1f}%")
    colC.metric("💰 Profit Total", f"{profit_total:.2f}")
    colD.metric("📉 Drawdown Max", f"{drawdown:.2f}")
    colE.metric("⚖️ Profit Moyen", f"{profit_moyen:.2f}")
    colF.metric("🏆 Meilleur Setup", meilleur_setup)

    # ===== GRAPHIQUE ÉVOLUTION =====
    fig_cumul = px.line(
        df,
        x="Date",
        y="Cumul",
        markers=True,
        title="📈 Évolution des gains/pertes cumulés",
        color_discrete_sequence=["#4CAF50"]
    )

    # ===== GRAPHE CIRCULAIRE =====
    setup_stats = df.groupby("Setup").agg({
        "Résultat (pips/$)": "count",
        "Pertinence": "mean"
    }).reset_index().rename(columns={"Résultat (pips/$)": "Nombre de trades"})

    fig_pie = px.pie(
        setup_stats,
        names="Setup",
        values="Nombre de trades",
        title="🧩 Répartition des setups (Pertinence moyenne affichée)",
        hover_data=["Pertinence"],
        color_discrete_sequence=px.colors.qualitative.Set3
    )

    # ===== AFFICHAGE DES GRAPHIQUES =====
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.plotly_chart(fig_cumul, use_container_width=True)
    with col_g2:
        st.plotly_chart(fig_pie, use_container_width=True)

else:
    st.warning("Ajoute au moins un trade pour voir le tableau de bord.")
