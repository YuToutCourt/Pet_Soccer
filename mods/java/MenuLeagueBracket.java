// [mod] Playoffs de la ligue (mode Ligue, ModLeagueMode / ModLeague) : tableau des gagnants en haut, des perdants en bas,
// grande finale (et revanche éventuelle) à droite, prochain match et dernier résultat du joueur en bas. Chaque match est
// une case « logo score logo », reliée par un trait à la case où va son vainqueur.
// Ouvert par MenuLeague (où ramène le retour de match). Écran généré par mods/ui/make_league_scr.py
// (prévu pour 8 qualifiés au plus), voir notes/league.md. Ligue en ligne : comme MenuLeague.
public class MenuLeagueBracket extends SoccerUserInterface {
   static final int _WB_ROUNDS = 3;
   static final int _LB_ROUNDS = 4;
   static final int[] _WB_SLOTS = new int[]{4, 2, 1};
   static final int[] _LB_SLOTS = new int[]{2, 2, 1, 1};
   // traits « le vainqueur va vers » (case de départ, case d'arrivée) : mêmes indices que LINKS dans make_league_scr.py
   // (ID_K<n>_H1 / _V / _H2) ; ne sont montrés que ceux du tableau réel (8 ou 4 qualifiés)
   static final String[][] _LINKS = new String[][]{
      {"W0_0", "W1_0"}, {"W0_1", "W1_0"}, {"W0_2", "W1_1"}, {"W0_3", "W1_1"},
      {"W1_0", "W2_0"}, {"W1_1", "W2_0"}, {"W1_0", "G"}, {"W2_0", "G"},
      {"L0_0", "L1_0"}, {"L0_1", "L1_1"}, {"L1_0", "L2_0"}, {"L1_1", "L2_0"}, {"L1_0", "G"},
      {"L2_0", "L3_0"}, {"L3_0", "G"}
   };
   java.util.Hashtable m_tSlotMatch = new java.util.Hashtable(); // case -> match affiché (Integer)
   UIStatic m_cTitle = null;
   UIStatic m_cMsg0 = null;
   UIStatic m_cMsg1 = null;
   UIMenuButton m_cPlay = null;
   UIMenuButton m_cBack = null;
   UIStaticBlinking m_cInfoScreenText = null;
   UIWindow m_cInfoScreen = null;
   float m_fInfoTime = 5.0F;
   int m_nShownVersion = -1; // ligue en ligne : version de l'état affiché

   MenuLeagueBracket() {
      super.m_sFiles = new String[]{"data\\menu\\scr\\LeagueBracket640.scr", "data\\menu\\scr\\LeagueBracket.scr", "data\\menu\\scr\\LeagueBracket1024.scr"};
   }

   public void OnInit() {
      super.OnInit();
      this.m_cTitle = (UIStatic)this.GetElem("ID_TITLE");
      this.m_cMsg0 = (UIStatic)this.GetElem("ID_MSG0");
      this.m_cMsg1 = (UIStatic)this.GetElem("ID_MSG1");
      this.m_cPlay = (UIMenuButton)this.GetElem("ID_OK");
      this.m_cBack = (UIMenuButton)this.GetElem("ID_CANCEL");
      this.m_cInfoScreenText = (UIStaticBlinking)this.GetElem("ID_INFO_SCREEN_TEXT");
      this.m_cInfoScreen = this.GetElem("ID_INFO_SCREEN");
      this.m_cInfoScreen.Hide();
      this.m_cInfoScreen.SetAlphaForAll(0.75F);
      this.AddToSlideIn(this.m_cPlay);
      this.AddToSlideIn(this.m_cBack);
      this.ProcessKb(true);
   }

   public void Show() {
      boolean bOnline = ModOnlineLeague.m_bView;
      ModLeague l = ModOnlineLeague.GetViewLeague();
      if (l == null || l.m_nPhase == ModLeague._PHASE_LEAGUE) {
         int nUI = l != null ? SoccerMainMenuModule._UI_LEAGUE : (bOnline ? SoccerMainMenuModule._UI_ONLINE_LEAGUE : 0);
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(nUI);
         return;
      }

      // résultat du dernier match de playoffs (une seule annonce)
      int nReport = -2;
      if (bOnline) {
         ModOnlineLeague.m_bScreen = true;
      } else {
         CoreLogic.m_bLeague = true;
         if (ModLeagueMode.m_bHasLast && !ModLeagueMode.m_bLastLeague) {
            nReport = ModLeagueMode.m_nLastResult;
         }

         ModLeagueMode.m_bHasLast = false;
      }

      this.Refresh(l, nReport);
      this.m_nShownVersion = ModOnlineLeague.m_nVersion;
      super.m_sTitle = "";
      MenuLeague.ShowBackLogo(this, false);
      this.CenterCursor();
      super.Show();
      this.DisableCallMethod("Tick");
      if (bOnline) {
         this.CallMethodEvery("Tick", 0.5F);
      }
      if (nReport == ModLeague._RES_CHAMPION) {
         this.ShowInfoScreen(Text.Get("&LeagueInfoWon&"));
      } else if (nReport == ModLeague._RES_REPLAY) {
         this.ShowInfoScreen(Text.Get("&LeagueInfoReplay&"));
      } else if (nReport == ModLeague._RES_OUT) {
         this.ShowInfoScreen(Text.Get("&LeagueInfoOut&"));
      } else if (nReport == ModLeague._RES_CONTINUE && this.DroppedToLosers(l)) {
         this.ShowInfoScreen(Text.Get("&LeagueInfoLosers&"));
      }
   }

   public void Hide() {
      this.DisableCallMethod("Tick");
      if (ModOnlineLeague.m_bView) {
         ModOnlineLeague.m_bScreen = false;
      }

      MenuLeague.ShowBackLogo(this, true);
      super.Hide();
   }

   // ligue en ligne : le tableau avance pendant qu'on le regarde
   void Tick() {
      ModLeague l = ModOnlineLeague.GetViewLeague();
      if (l == null) {
         this.GoToMainMenu();
      } else if (this.m_nShownVersion != ModOnlineLeague.m_nVersion) {
         this.m_nShownVersion = ModOnlineLeague.m_nVersion;
         this.Refresh(l, -2);
      }
   }

   // le dernier match du joueur est une défaite dans le tableau des gagnants : il passe dans celui des perdants
   boolean DroppedToLosers(ModLeague l) {
      int m = this.GetLastPlayerMatch(l);
      return m >= 0 && l.m_tBType[m] == ModLeague._WB && l.GetLoser(m) == l.m_nPlayer && l.m_nPhase == ModLeague._PHASE_PLAYOFFS;
   }

   // dernier match joué par le joueur dans le tableau (-1 s'il n'en a pas)
   int GetLastPlayerMatch(ModLeague l) {
      int nLast = -1;

      for (int m = 0; m < l.m_nMatches; m++) {
         if (l.m_tBPlayed[m] && (l.m_tBA[m] == l.m_nPlayer || l.m_tBB[m] == l.m_nPlayer) && (nLast < 0 || l.m_tBDay[m] > l.m_tBDay[nLast])) {
            nLast = m;
         }
      }

      return nLast;
   }

   // nom d'un tour du tableau
   static String RoundName(ModLeague l, int nType, int nRound) {
      if (nType == ModLeague._GF) {
         return Text.Get("&LeagueRoundGF&");
      } else if (nType == ModLeague._GF2) {
         return Text.Get("&LeagueRoundGF2&");
      } else if (nType == ModLeague._WB) {
         int nFromEnd = l.GetWBRounds() - 1 - nRound;
         if (nFromEnd == 0) {
            return Text.Get(l.m_tSeed.length == 2 ? "&LeagueRoundFinal&" : "&LeagueRoundWBFinal&");
         } else {
            return Text.Get(nFromEnd == 1 ? "&LeagueRoundSemi&" : "&LeagueRoundQuarter&");
         }
      } else {
         return nRound == l.GetLBRounds() - 1 ? Text.Get("&LeagueRoundLBFinal&") : Text.Get("&LeagueRoundLB&") + " " + (nRound + 1);
      }
   }

   void SetHeader(String sId, String sText) {
      UIStatic s = (UIStatic)this.GetElem(sId);
      if (s != null) {
         s.SetText(sText);
         MenuLeague.SetColor(s, MenuLeague._GOLD);
      }
   }

   // un match du tableau dans la case sPrefix : logos ID_<prefix>_AL / _BL (« ? » dans _AN / _BN si l'équipe
   // n'est pas encore connue) et score ID_<prefix>_S ; m = -1 : case vide
   void SetSlot(ModLeague l, String sPrefix, int m) {
      String sId = "ID_" + sPrefix + "_";
      UIStatic s = (UIStatic)this.GetElem(sId + "S");
      UIWindow cBox = this.GetElem(sId + "BOX");
      if (s == null || cBox == null) {
         return;
      }

      boolean bShown = m >= 0 && l.m_tBActive[m];
      this.m_tSlotMatch.put(sPrefix, new Integer(bShown ? m : -1));
      // un cadre (FrameCornerSize) ne s'efface pas par l'alpha : la case vide est cachée
      if (bShown) {
         cBox.Show();
      } else {
         cBox.Hide();
      }

      if (!bShown) {
         this.SetTeamLogo(l, sId + "A", -1, -1, false);
         this.SetTeamLogo(l, sId + "B", -1, -1, false);
         s.SetText("");
         return;
      }

      int a = l.m_tBA[m];
      int b = l.m_tBB[m];
      boolean bPlayed = l.m_tBPlayed[m];
      this.SetTeamLogo(l, sId + "A", m, a, true);
      this.SetTeamLogo(l, sId + "B", m, b, true);
      s.SetText(bPlayed ? l.m_tBGA[m] + " - " + l.m_tBGB[m] : "-");
      // la couleur du score dit à qui est le match (le joueur en or, un autre humain en bleu)
      float[] c = MenuLeague._WHITE;
      if (a == l.m_nPlayer || b == l.m_nPlayer) {
         c = MenuLeague._GOLD;
      } else if (a >= 0 && l.IsOtherHuman(a) || b >= 0 && l.IsOtherHuman(b)) {
         c = MenuOnlineLeague._HUMAN;
      } else if (!bPlayed) {
         c = MenuLeague._GREY;
      }

      MenuLeague.SetColor(s, c);
   }

   int SlotMatch(String sPrefix) {
      Integer m = (Integer)this.m_tSlotMatch.get(sPrefix);
      return m != null ? m.intValue() : -1;
   }

   // traits entre les cases : seulement si la case d'arrivée reçoit bien le vainqueur de celle de départ ;
   // plus pâles tant que le match de départ n'est pas joué
   void SetLinks(ModLeague l) {
      for (int k = 0; k < _LINKS.length; k++) {
         int m = this.SlotMatch(_LINKS[k][0]);
         int t = this.SlotMatch(_LINKS[k][1]);
         boolean bShown = m >= 0 && t >= 0 && (l.m_tBSrcA[t] == ModLeague._SRC_WIN + m || l.m_tBSrcB[t] == ModLeague._SRC_WIN + m);
         float a = !bShown ? 0.0F : (l.m_tBPlayed[m] ? 1.0F : 0.35F);
         String[] tPart = new String[]{"_H1", "_V", "_H2"};

         for (int i = 0; i < tPart.length; i++) {
            UIWindow w = this.GetElem("ID_K" + k + tPart[i]);
            if (w != null) {
               w.SetTextureAlpha(a);
            }
         }
      }
   }

   // logo d'une équipe du tableau, terni pour le perdant d'un match joué ; bShown faux : case vide
   void SetTeamLogo(ModLeague l, String sId, int m, int nTeam, boolean bShown) {
      UIWindow w = this.GetElem(sId + "L");
      UIStatic q = (UIStatic)this.GetElem(sId + "N");
      if (w == null || q == null) {
         return;
      }

      if (nTeam < 0) {
         MenuLeague.SetLogo(w, -1);
         q.SetText(bShown ? "?" : "");
         MenuLeague.SetColor(q, MenuLeague._GREY);
      } else {
         MenuLeague.SetLogo(w, l.m_tTeam[nTeam]);
         w.SetTextureAlpha(l.m_tBPlayed[m] && l.GetLoser(m) == nTeam ? 0.3F : 1.0F);
         q.SetText("");
      }
   }

   void SetMsg(UIStatic s, String sText, float[] c) {
      s.SetText(sText);
      MenuLeague.SetColor(s, c);
   }

   void Refresh(ModLeague l, int nReport) {
      this.m_cTitle.SetText(Text.Get("&LeagueTitle&"));
      int nWB = l.GetWBRounds();
      int nLB = l.GetLBRounds();

      for (int r = 0; r < _WB_ROUNDS; r++) {
         this.SetHeader("ID_WH" + r, r < nWB ? RoundName(l, ModLeague._WB, r) : "");

         for (int i = 0; i < _WB_SLOTS[r]; i++) {
            this.SetSlot(l, "W" + r + "_" + i, r < nWB ? l.FindMatch(ModLeague._WB, r, i) : -1);
         }
      }

      for (int r = 0; r < _LB_ROUNDS; r++) {
         this.SetHeader("ID_LH" + r, r < nLB ? RoundName(l, ModLeague._LB, r) : "");

         for (int i = 0; i < _LB_SLOTS[r]; i++) {
            this.SetSlot(l, "L" + r + "_" + i, r < nLB ? l.FindMatch(ModLeague._LB, r, i) : -1);
         }
      }

      int nGF = l.FindMatch(ModLeague._GF, 0, 0);
      int nGF2 = l.FindMatch(ModLeague._GF2, 0, 0);
      this.SetHeader("ID_GH", nGF >= 0 ? RoundName(l, ModLeague._GF, 0) : "");
      this.SetSlot(l, "G", nGF);
      boolean bGF2 = nGF2 >= 0 && l.m_tBActive[nGF2];
      this.SetHeader("ID_GH2", bGF2 ? RoundName(l, ModLeague._GF2, 0) : "");
      this.SetSlot(l, "G2", bGF2 ? nGF2 : -1);
      this.SetLinks(l);
      // 1re ligne : prochain match ou issue des playoffs
      int nNext = l.GetPlayerMatch();
      if (l.m_nPhase == ModLeague._PHASE_OVER) {
         if (l.m_nChampion == l.m_nPlayer) {
            this.SetMsg(this.m_cMsg0, Text.Get("&LeagueChampionPlayer&"), MenuLeague._GOLD);
         } else {
            this.SetMsg(this.m_cMsg0, Text.Get("&LeagueChampion&") + " : " + MenuLeague.TeamName(l.m_tTeam[l.m_nChampion]), MenuLeague._WHITE);
         }

         this.m_cPlay.SetText(Text.Get("&MenuMenu&"));
         this.m_cBack.Hide();
      } else if (nNext >= 0) {
         int h = l.m_tTeam[l.GetHost(nNext)];
         int g = l.m_tTeam[l.GetGuest(nNext)];
         this.SetMsg(
            this.m_cMsg0,
            Text.Get("&LeagueNextMatch&") + " : " + MenuLeague.TeamName(h) + Text.Get("&NowPlayingAnd&") + MenuLeague.TeamName(g)
               + " (" + RoundName(l, l.m_tBType[nNext], l.m_tBRound[nNext]) + ")",
            MenuLeague._WHITE
         );
         this.m_cPlay.SetText(Text.Get("&LeaguePlay&"));
         this.m_cBack.Show();
      } else {
         this.SetMsg(this.m_cMsg0, "", MenuLeague._WHITE);
         this.m_cPlay.SetText(Text.Get("&MenuMenu&"));
         this.m_cBack.Show();
      }

      this.m_cBack.SetText(Text.Get("&MenuBack&"));
      // 2e ligne : dernier résultat du joueur
      int nLast = this.GetLastPlayerMatch(l);
      if (nReport == ModLeague._RES_REPLAY) {
         this.SetMsg(this.m_cMsg1, Text.Get("&LeagueInfoReplay&"), MenuLeague._GOLD);
      } else if (nLast >= 0) {
         boolean bMineA = l.m_tBA[nLast] == l.m_nPlayer;
         boolean bWon = l.GetWinner(nLast) == l.m_nPlayer;
         int nOpp = bMineA ? l.m_tBB[nLast] : l.m_tBA[nLast];
         int nFor = bMineA ? l.m_tBGA[nLast] : l.m_tBGB[nLast];
         int nAgainst = bMineA ? l.m_tBGB[nLast] : l.m_tBGA[nLast];
         String sText = Text.Get(bWon ? "&LeagueLastWin&" : "&LeagueLastLoss&")
            + " "
            + nFor
            + "-"
            + nAgainst
            + " "
            + Text.Get("&LeagueAgainst&")
            + " "
            + MenuLeague.TeamName(l.m_tTeam[nOpp])
            + " ("
            + RoundName(l, l.m_tBType[nLast], l.m_tBRound[nLast])
            + ")";
         if (nReport != -2 && ModLeagueMode.m_bLastGolden) {
            sText = sText + " - " + Text.Get("&SurvivalGolden&");
         } else if (!bWon && l.m_tBType[nLast] == ModLeague._WB && l.m_nPhase == ModLeague._PHASE_PLAYOFFS) {
            sText = sText + " - " + Text.Get("&LeagueToLosers&");
         }

         this.SetMsg(this.m_cMsg1, sText, bWon ? MenuLeague._GREEN : MenuLeague._RED);
      } else if (!l.IsPlayerQualified()) {
         this.SetMsg(this.m_cMsg1, Text.Get("&LeagueNotQualified&") + " (" + (l.GetRank(l.m_nPlayer) + 1) + ")", MenuLeague._RED);
      } else {
         this.SetMsg(this.m_cMsg1, Text.Get("&LeagueQualified&") + " (" + (l.GetRank(l.m_nPlayer) + 1) + ")", MenuLeague._GREEN);
      }

      // ligue en ligne : les matchs se lancent depuis l'écran de la ligue en ligne, « retour » y ramène
      if (ModOnlineLeague.m_bView) {
         this.m_cPlay.Hide();
         this.m_cBack.Show();
      } else {
         this.m_cPlay.Show();
      }
   }

   void OnOK() {
      this.HideInfoScreen();
      if (ModOnlineLeague.m_bView) {
         return;
      }

      ModLeague l = ModLeagueMode.GetLeague();
      if (l == null || l.m_nPhase == ModLeague._PHASE_OVER) {
         // ligue terminée : elle est retirée de league.dat (les matchs restent dans l'historique du profil)
         ModLeagueMode.Stop();
         this.GoToMainMenu();
      } else if (ModLeagueMode.PrepareMatch()) {
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(9);
      }
   }

   void OnBack() {
      this.HideInfoScreen();
      this.GoToMainMenu();
   }

   void GoToMainMenu() {
      if (ModOnlineLeague.m_bView) {
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_ONLINE_LEAGUE); // ligue en ligne
         return;
      }

      CoreLogic.m_bLeague = false;
      ((SoccerMainMenuModule)this.GetModule()).ShowUI(0);
   }

   void ShowInfoScreen(String sText) {
      this.DisableCallMethod("HideInfoScreen");
      this.m_cInfoScreenText.SetText(sText);
      this.m_cInfoScreenText.m_fBlinkTime = this.m_fInfoTime;
      this.m_cInfoScreenText.m_fBlinkHide = 0.15F;
      this.m_cInfoScreen.Show();
      this.m_cInfoScreenText.Show();
      this.m_cInfoScreenText.Fade();
      this.CallMethodIn("HideInfoScreen", this.m_fInfoTime);
   }

   void HideInfoScreen() {
      if (this.m_cInfoScreenText != null) {
         this.m_cInfoScreenText.EndFade();
         this.m_cInfoScreen.Hide();
      }

      this.DisableCallMethod("HideInfoScreen");
   }

   void OnUICommand(UIWindow cSender, int nCommand) {
      super.OnUICommand(cSender, nCommand);
      if (nCommand == 0 && cSender.m_sId != null) {
         if (cSender.m_sId.equals("ID_OK")) {
            this.OnOK();
         } else if (cSender.m_sId.equals("ID_CANCEL")) {
            this.OnBack();
         }
      }
   }
}
