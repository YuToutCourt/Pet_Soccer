// [mod] Écran « tournoi en ligne » (ModOnlineCup), ouvert depuis l'accueil « en ligne » (bouton « tournoi »). Trois états :
// - pas de tournoi : « créer » (délai d'un tour et durée des mi-temps choisis ici) ou « rejoindre » celui dont on tape
//   le code (sans code : le dernier ouvert), « équipe » ;
// - tournoi pas lancé : les joueurs (16 places), « équipe », « quitter », « lancer » (créateur, tournoi complet) ;
// - tournoi lancé : le cadre de droite montre les poules (4 poules de 4, place, points, différence de buts) ou le
//   tableau (quarts, demies, finale) : « poules » / « tableau » passe de l'un à l'autre. « équipe » choisit l'équipe des
//   prochains matchs, « quitter » (mes matchs suivants sont perdus par forfait), « passer » le tour (créateur),
//   « jouer » : l'attente de l'adversaire, puis le match en ligne dans le salon ouvert par le serveur. Le créateur
//   clique un joueur (zone invisible ID_MEMBERS) pour le déclarer forfait.
// Même écran que la ligue en ligne (mods/ui/make_online_league_scr.py, OnlineCup*.scr). Voir notes/online-cup.md.
public class MenuOnlineCup extends SoccerUserInterface {
   static final int _ROWS = 16; // lignes du cadre de droite : deux colonnes de 8
   static final int _MSG_ROWS = 3;
   static final float _TICK = 0.2F;
   static final int DLG_LEAVE = 71;
   static final int DLG_SKIP = 72;
   static final int DLG_FORFEIT = 73;
   static final int _STATE_NONE = 0;
   static final int _STATE_LOBBY = 1;
   static final int _STATE_STARTED = 2;
   static final float[] _GREY = MenuOnlineLeague._GREY;
   static final float[] _LIGHT = MenuOnlineLeague._LIGHT;
   // premier tour du tableau : (place, poule) contre (place, poule), places à partir de 0 (cup.FIRST_KO)
   static final int[][] _FIRST_KO_1 = new int[][]{{0, 0, 1, 0}};
   static final int[][] _FIRST_KO_2 = new int[][]{{0, 0, 1, 1}, {0, 1, 1, 0}};
   static final int[][] _FIRST_KO_4 = new int[][]{{0, 0, 1, 1}, {0, 2, 1, 3}, {0, 1, 1, 0}, {0, 3, 1, 2}};
   UIStatic m_cStatus = null;
   UIEdit m_cCode = null;
   UIStatic m_cMyTeam = null;
   UIButton m_cAction1 = null;
   UIButton m_cAction2 = null;
   UIButton m_cAction3 = null;
   UIButton m_cAction4 = null;
   UIStatic m_cDelay = null;
   UIStatic m_cHalf = null;
   UIWindow[] m_tDelayRow = new UIWindow[4]; // libellé, <, valeur, > : cachés une fois le tournoi lancé (place de « passer »)
   UIWindow[] m_tArrows = new UIWindow[4]; // < et > du délai et de la durée : cachés une fois le tournoi créé
   UIStatic[] m_tName = new UIStatic[_ROWS];
   UIStatic[] m_tTeam = new UIStatic[_ROWS];
   int[] m_tRowMember = new int[_ROWS]; // joueur montré sur chaque ligne, -1 : aucun (clic du créateur = forfait)
   UIStatic m_cRound = null;
   UIStatic[] m_tMsg = new UIStatic[_MSG_ROWS];
   UIButton m_cOk = null;
   UIButton m_cBack = null;
   UIWindow m_cMembers = null;
   UIStatic m_cPlayersFrame = null;
   UIStatic m_cTitle = null;
   int m_nForfeitMember = -1;
   boolean m_bBracket = false; // le cadre de droite montre le tableau (sinon les poules)
   int m_nShownRound = -2; // tour vu au dernier rafraîchissement : le tableau s'affiche de lui-même quand il commence
   java.util.Hashtable m_tShown = new java.util.Hashtable();
   int m_nWasState = -1;
   boolean m_bBadCode = false;

   MenuOnlineCup() {
      super.m_sFiles = new String[]{"data\\menu\\scr\\OnlineCup640.scr", "data\\menu\\scr\\OnlineCup.scr", "data\\menu\\scr\\OnlineCup1024.scr"};
   }

   public void OnInit() {
      super.OnInit();
      this.m_cStatus = (UIStatic)this.GetElem("ID_STATUS");
      this.m_cCode = (UIEdit)this.GetElem("ID_CODE");
      this.m_cCode.m_sForbiddenChars = "\\/~!@#$%^&*_+|{}[]<>?,'\"` .;:-=()0123456789";
      this.m_cMyTeam = (UIStatic)this.GetElem("ID_MYTEAM");
      this.m_cAction1 = (UIButton)this.GetElem("ID_ACTION1");
      this.m_cAction2 = (UIButton)this.GetElem("ID_ACTION2");
      this.m_cAction3 = (UIButton)this.GetElem("ID_ACTION3");
      this.m_cAction4 = (UIButton)this.GetElem("ID_ACTION4");
      this.m_cDelay = (UIStatic)this.GetElem("ID_DELAY_VALUE");
      this.m_cHalf = (UIStatic)this.GetElem("ID_HALF_VALUE");
      this.m_tDelayRow[0] = this.GetElem("ID_DELAY_LABEL");
      this.m_tDelayRow[1] = this.GetElem("ID_DELAY_PREV");
      this.m_tDelayRow[2] = this.GetElem("ID_DELAY_VALUE");
      this.m_tDelayRow[3] = this.GetElem("ID_DELAY_NEXT");
      this.m_tArrows[0] = this.GetElem("ID_DELAY_PREV");
      this.m_tArrows[1] = this.GetElem("ID_DELAY_NEXT");
      this.m_tArrows[2] = this.GetElem("ID_HALF_PREV");
      this.m_tArrows[3] = this.GetElem("ID_HALF_NEXT");

      for (int i = 0; i < _ROWS; i++) {
         this.m_tName[i] = (UIStatic)this.GetElem("ID_P" + i + "_NAME");
         this.m_tTeam[i] = (UIStatic)this.GetElem("ID_P" + i + "_TEAM");
      }

      this.m_cRound = (UIStatic)this.GetElem("ID_ROUND");
      this.m_cMembers = this.GetElem("ID_MEMBERS");
      this.m_cPlayersFrame = (UIStatic)this.GetElem("ID_FRAME_PLAYERS");
      this.m_cTitle = (UIStatic)this.GetElem("ID_TITLE");

      for (int i = 0; i < _MSG_ROWS; i++) {
         this.m_tMsg[i] = (UIStatic)this.GetElem("ID_MSG" + i);
      }

      this.m_cOk = (UIButton)this.GetElem("ID_OK");
      this.m_cBack = (UIButton)this.GetElem("ID_CANCEL");
      this.AddToSlideIn(this.m_cOk);
      this.AddToSlideIn(this.m_cBack);
      this.m_tShown.clear();
      this.m_nWasState = -1;
   }

   public void Show() {
      ModOnlineCup.EndMatchMode(); // retour d'un match du tournoi
      ModLobby.OnScreenShown(); // mon équipe (valable pour ce profil) et l'équipe de gauche pour le choix d'équipe
      ModOnlineCup.m_bScreen = true;
      ModOnlineCup.m_bPickTeam = false;
      ModOnlineCup.m_lNextSend = 0L;
      this.m_bBadCode = false;
      this.m_tShown.clear();
      this.m_nWasState = -1;
      this.Refresh();
      super.m_sTitle = "";
      this.CenterCursor();
      super.Show();
      this.DisableCallMethod("Tick");
      this.CallMethodEvery("Tick", _TICK);
   }

   public void Hide() {
      ModOnlineCup.StopWaiting(""); // l'attente de l'adversaire ne vit que sur cet écran
      this.DisableCallMethod("Tick");
      ModOnlineCup.m_bScreen = false;
      super.Hide();
   }

   void Tick() {
      this.AutoFrame();
      if (ModOnlineCup.FriendFrame()) {
         return; // le match se charge
      }

      this.Refresh();
   }

   // ---------------------------------------------------------------- affichage

   void Set(UIStatic cWnd, String sText, float[] c) {
      if (cWnd == null) {
         return;
      }

      String sKey = (c != null ? c[0] + "," + c[1] + "," + c[2] + "|" : "") + sText;
      if (!sKey.equals(this.m_tShown.get(cWnd))) {
         this.m_tShown.put(cWnd, sKey);
         cWnd.SetText(sText);
         if (c != null) {
            cWnd.SetTextColor(c[0], c[1], c[2]);
         }
      }
   }

   void Set(UIStatic cWnd, String sText) {
      this.Set(cWnd, sText, null);
   }

   void SetButton(UIButton cButton, String sText, boolean bShown, boolean bEnabled) {
      if (cButton == null) {
         return;
      }

      String sKey = (bShown ? "1" : "0") + (bEnabled ? "1" : "0") + sText;
      if (!sKey.equals(this.m_tShown.get(cButton))) {
         this.m_tShown.put(cButton, sKey);
         cButton.SetText(sText);
         cButton.SetDisabled(!bEnabled);
         if (bShown) {
            cButton.Show();
         } else {
            cButton.Hide();
         }
      }
   }

   void ShowWindow(UIWindow w, boolean bShown) {
      Boolean b = new Boolean(bShown);
      if (w != null && !b.equals(this.m_tShown.get(w))) {
         this.m_tShown.put(w, b);
         if (bShown) {
            w.Show();
         } else {
            w.Hide();
         }
      }
   }

   static String T(String sKey) {
      return Text.Get("&" + sKey + "&");
   }

   int GetState() {
      if (!ModOnlineCup.m_bHave) {
         return _STATE_NONE;
      }

      return ModOnlineCup.IsStarted() ? _STATE_STARTED : _STATE_LOBBY;
   }

   void Refresh() {
      boolean bOnline = ModLobby.m_nNet == ModLobby._NET_ONLINE;
      boolean bBusy = ModOnlineCup.IsBusy();
      int nState = this.GetState();
      if (nState != this.m_nWasState) {
         if (this.m_nWasState >= 0) {
            this.m_tShown.clear();
         }

         this.m_nWasState = nState;
         this.m_cCode.SetCheck(false);
         this.m_cCode.SetDisabled(false);
         this.m_cCode.SetText(nState == _STATE_NONE ? "" : ModOnlineCup.m_sCode);
         this.m_cCode.SetDisabled(nState != _STATE_NONE);
      }

      // le tableau s'affiche de lui-même quand il commence (et au retour sur l'écran pendant le tableau)
      int nRound = nState == _STATE_STARTED ? ModOnlineCup.m_nRound : -1;
      if (nRound != this.m_nShownRound) {
         if (this.m_nShownRound == -2 || nRound >= ModOnlineCup._GROUP_ROUNDS || nRound < 0) {
            this.m_bBracket = nRound >= ModOnlineCup._GROUP_ROUNDS || ModOnlineCup.IsOver();
         }

         this.m_nShownRound = nRound;
      }

      this.RefreshStatus(nState, bOnline);
      this.Set(this.m_cMyTeam, MenuOnlineLeague.Fits(this.m_cMyTeam, T("CupOnMyTeam") + MenuOnlineLeague.TeamName(ModLobby.m_nMyAnimal),
         T("CupOnMyTeam") + MenuOnlineLeague.TeamMin(ModLobby.m_nMyAnimal)), MenuLeague._GOLD);
      if (nState == _STATE_STARTED) {
         if (this.m_bBracket) {
            this.RefreshBracket();
         } else {
            this.RefreshGroups();
         }
      } else {
         this.RefreshMembers(nState);
      }

      this.RefreshButtons(nState, bOnline, bBusy);
      this.RefreshMessages(nState, bOnline, bBusy);
   }

   void RefreshStatus(int nState, boolean bOnline) {
      int me = ModOnlineCup.m_nMe;
      if (!bOnline) {
         this.Set(this.m_cStatus, MenuOnline.NetText(), ModLobby.m_nNet == ModLobby._NET_CONNECTING ? _LIGHT : MenuLeague._RED);
      } else if (nState == _STATE_NONE) {
         this.Set(this.m_cStatus, T("CupOnNone"), _LIGHT);
      } else if (nState == _STATE_LOBBY) {
         this.Set(this.m_cStatus, T("CupOnCode") + ModOnlineCup.m_sCode, MenuLeague._GOLD);
      } else if (ModOnlineCup.IsOver()) {
         this.Set(this.m_cStatus, T("CupOnOver"), MenuLeague._GOLD);
      } else if (me >= 0 && ModOnlineCup.IsGroupStage()) {
         // « Poule B : 2 / 4 (4 pts) »
         this.Set(this.m_cStatus, T("CupOnGroup") + ModOnlineCup.GroupLetter(ModOnlineCup.m_tGroup[me]) + " : " + (ModOnlineCup.m_tRank[me] + 1) + " / 4 ("
            + ModOnlineCup.m_tPoints[me] + T("CupOnPts") + ")", MenuLeague._GOLD);
      } else {
         this.Set(this.m_cStatus, ModOnlineCup.RoundText(ModOnlineCup.m_nRound), MenuLeague._GOLD);
      }
   }

   // Couleur d'un joueur : moi en or, parti en gris, pas connecté en gris clair, les autres en blanc
   static float[] MemberColor(int i) {
      if (i < 0 || i >= ModOnlineCup.m_nMembers) {
         return MenuLeague._WHITE;
      }

      int nFlags = ModOnlineCup.m_tMember[i];
      if ((nFlags & ModOnlineLeague._LGM_ME) != 0) {
         return MenuLeague._GOLD;
      } else if ((nFlags & ModOnlineLeague._LGM_LEFT) != 0) {
         return _GREY;
      } else if ((nFlags & ModOnlineLeague._LGM_ONLINE) == 0) {
         return _LIGHT;
      }

      return MenuLeague._WHITE;
   }

   static String Name(int i) {
      return i >= 0 && i < ModOnlineCup.m_nMembers ? ModOnlineCup.m_tName[i] : "-";
   }

   void SetRow(int r, String sName, String sRight, float[] c, int nMember) {
      if (r < 0 || r >= _ROWS) {
         return;
      }

      this.Set(this.m_tName[r], MenuOnlineLeague.Fit(this.m_tName[r], sName), c);
      this.Set(this.m_tTeam[r], sRight, c);
      this.m_tRowMember[r] = nMember;
   }

   void ClearRows() {
      for (int r = 0; r < _ROWS; r++) {
         this.SetRow(r, "", "", MenuLeague._WHITE, -1);
      }
   }

   // avant le départ : les joueurs, dans l'ordre d'arrivée
   void RefreshMembers(int nState) {
      for (int i = 0; i < _ROWS; i++) {
         if (nState == _STATE_NONE || i >= ModOnlineCup.m_nMembers) {
            this.SetRow(i, "", "", MenuLeague._WHITE, -1);
            continue;
         }

         int nFlags = ModOnlineCup.m_tMember[i];
         this.SetRow(i, ModOnlineCup.m_tName[i] + ((nFlags & ModOnlineLeague._LGM_OWNER) != 0 ? " *" : ""), "", MemberColor(i), i);
      }
   }

   // poules : A et B dans la colonne de gauche, C et D à droite ; « A1 Lucas » puis « 6 pts +3 »
   void RefreshGroups() {
      this.ClearRows();

      for (int i = 0; i < ModOnlineCup.m_nMembers; i++) {
         int g = ModOnlineCup.m_tGroup[i];
         int p = ModOnlineCup.m_tRank[i];
         if (g < 0 || p < 0 || p > 3) {
            continue;
         }

         int r = g / 2 * 8 + g % 2 * 4 + p;
         int nDiff = ModOnlineCup.m_tGoalsFor[i] - ModOnlineCup.m_tGoalsAgainst[i];
         String sDiff = nDiff > 0 ? "+" + nDiff : "" + nDiff;
         String sRight = ModOnlineCup.m_tPoints[i] + T("CupOnPts") + " " + sDiff;
         float[] c = MemberColor(i);
         if (c == MenuLeague._WHITE && p < 2 && !ModOnlineCup.IsGroupStage()) {
            c = MenuLeague._GREEN; // qualifié pour le tableau
         }

         this.SetRow(r, ModOnlineCup.GroupLetter(g) + (p + 1) + " " + ModOnlineCup.m_tName[i] + ((ModOnlineCup.m_tMember[i] & ModOnlineLeague._LGM_OWNER) != 0 ? " *" : ""),
            MenuOnlineLeague.Fits(this.m_tTeam[r], sRight, ModOnlineCup.m_tPoints[i] + " " + sDiff), c, i);
      }
   }

   int[][] FirstKo() {
      int g = ModOnlineCup.m_nGroups;
      return g >= 4 ? _FIRST_KO_4 : (g == 2 ? _FIRST_KO_2 : _FIRST_KO_1);
   }

   // Le joueur à cette place de cette poule maintenant (pour annoncer le tableau pendant les poules), -1 sinon
   static int AtRank(int nRank, int nGroup) {
      for (int i = 0; i < ModOnlineCup.m_nMembers; i++) {
         if (ModOnlineCup.m_tGroup[i] == nGroup && ModOnlineCup.m_tRank[i] == nRank) {
            return i;
         }
      }

      return -1;
   }

   // tableau : chaque match sur deux lignes (joueur, score) ; 16 joueurs : les quarts à gauche, demies et finale à droite,
   // le champion en bas. Pendant les poules, le premier tour annonce « 1A Lucas » (place actuelle) en gris clair.
   void RefreshBracket() {
      this.ClearRows();
      int r = 0;
      int nFirst = ModOnlineCup._GROUP_ROUNDS;
      int[][] tSeeds = this.FirstKo();

      for (int nRound = nFirst; nRound < ModOnlineCup.m_nRounds; nRound++) {
         int nCount = tSeeds.length >> (nRound - nFirst); // matchs de ce tour
         int nSeen = 0;

         for (int k = 0; k < ModOnlineCup.m_nMatches; k++) {
            if (ModOnlineCup.m_tMatchRound[k] != nRound || ModOnlineCup.m_tMatchGroup[k] >= 0) {
               continue;
            }

            this.BracketMatch(r, k);
            r += 2;
            nSeen++;
         }

         for (; nSeen < nCount; nSeen++) {
            // match pas encore connu
            if (nRound == nFirst) {
               int[] s = tSeeds[nSeen];
               int a = AtRank(s[0], s[1]);
               int b = AtRank(s[2], s[3]);
               this.SetRow(r, (s[0] + 1) + ModOnlineCup.GroupLetter(s[1]) + " " + (a >= 0 ? Name(a) : ""), "", _LIGHT, a);
               this.SetRow(r + 1, (s[2] + 1) + ModOnlineCup.GroupLetter(s[3]) + " " + (b >= 0 ? Name(b) : ""), "", _LIGHT, b);
            } else {
               this.SetRow(r, "-", "", _GREY, -1);
               this.SetRow(r + 1, "-", "", _GREY, -1);
            }

            r += 2;
         }
      }

      // le champion, en bas de la colonne de droite (ou sous le tableau s'il est court)
      int nChampion = ModOnlineCup.m_nChampion;
      if (nChampion >= 0) {
         int nRow = r <= 8 ? r + 1 : _ROWS - 1;
         this.SetRow(nRow, T("CupOnChampion") + Name(nChampion), "", MenuLeague._GOLD, nChampion);
      }
   }

   void BracketMatch(int r, int k) {
      int a = ModOnlineCup.m_tA[k];
      int b = ModOnlineCup.m_tB[k];
      int w = ModOnlineCup.Winner(k);
      int nState = ModOnlineCup.m_tState[k];
      String sA = "";
      String sB = "";
      if (nState == ModOnlineCup._PLAYED) {
         sA = "" + ModOnlineCup.m_tGoalsA[k];
         sB = "" + ModOnlineCup.m_tGoalsB[k];
      } else if (nState != ModOnlineCup._PENDING) {
         sA = nState == ModOnlineCup._FORFEIT_A || nState == ModOnlineCup._DOUBLE ? T("CupOnForfeitShort") : "";
         sB = nState == ModOnlineCup._FORFEIT_B || nState == ModOnlineCup._DOUBLE ? T("CupOnForfeitShort") : "";
      }

      this.SetRow(r, Name(a), sA, this.BracketColor(a, w, nState), a);
      this.SetRow(r + 1, Name(b), sB, this.BracketColor(b, w, nState), b);
   }

   float[] BracketColor(int i, int nWinner, int nState) {
      if (nState == ModOnlineCup._PENDING) {
         return MemberColor(i);
      }

      if (i == nWinner) {
         return i == ModOnlineCup.m_nMe ? MenuLeague._GOLD : MenuLeague._GREEN;
      }

      return _GREY;
   }

   void RefreshButtons(int nState, boolean bOnline, boolean bBusy) {
      boolean bCan = bOnline && !bBusy;
      boolean bOwner = ModOnlineCup.IsOwner();
      boolean bInMatch = ModOnlineCup.m_bWaitFriend || ModLobby.InRoom();
      if (nState == _STATE_NONE) {
         this.SetButton(this.m_cAction1, T("LeagueOnCreate"), true, bCan);
         this.SetButton(this.m_cAction2, T("LeagueOnJoin"), true, bCan);
         this.SetButton(this.m_cAction3, T("LeagueOnTeam"), true, !bBusy);
         this.SetButton(this.m_cAction4, "", false, false);
         this.SetButton(this.m_cOk, T("LeagueOnStart"), false, false);
         this.Set(this.m_cDelay, ModOnlineLeague.DelayText(ModOnlineCup._DELAYS[ModOnlineCup.m_nDelayIndex]));
         this.Set(this.m_cHalf, CoreLogic._HALF_TIMES[ModOnlineCup.m_nHalfIndex] + T("OnlineMinutes"));
      } else if (nState == _STATE_LOBBY) {
         this.SetButton(this.m_cAction1, T("LeagueOnTeam"), true, !bBusy);
         this.SetButton(this.m_cAction2, "", false, false);
         this.SetButton(this.m_cAction3, T("LeagueOnLeave"), true, bCan);
         this.SetButton(this.m_cAction4, "", false, false);
         this.SetButton(this.m_cOk, T("LeagueOnStart"), bOwner, bCan && ModOnlineCup.m_nMembers >= ModOnlineCup.m_nSize);
         this.Set(this.m_cDelay, ModOnlineLeague.DelayText(ModOnlineCup.m_nDelay));
         this.Set(this.m_cHalf, ModOnlineCup.m_nHalf + T("OnlineMinutes"));
      } else {
         this.SetButton(this.m_cAction1, T(this.m_bBracket ? "CupOnShowGroups" : "CupOnShowBracket"), true, true);
         this.SetButton(this.m_cAction2, T("LeagueOnTeam"), true, !bBusy && !bInMatch);
         this.SetButton(this.m_cAction3, T("LeagueOnLeave"), true, bCan);
         this.SetButton(this.m_cAction4, T("LeagueOnSkip"), bOwner && !ModOnlineCup.IsOver(), bCan);
         if (ModOnlineCup.m_bWaitFriend) {
            this.SetButton(this.m_cOk, T("LeagueOnCancel"), true, true);
         } else {
            boolean bNext = ModOnlineCup.m_nMyKey >= 0 && !ModOnlineCup.IsOver();
            this.SetButton(this.m_cOk, T("LeagueOnPlay"), bNext, bCan && ModOnlineCup.CanPlay() && !ModLobby.InRoom());
         }

         this.Set(this.m_cHalf, ModOnlineCup.m_nHalf + T("OnlineMinutes"));
      }

      this.SetButton(this.m_cBack, T("MenuBack"), true, true);
      // une fois lancé, « passer » prend la place de la ligne du délai
      boolean bDelayRow = nState != _STATE_STARTED;

      for (int i = 0; i < this.m_tDelayRow.length; i++) {
         this.ShowWindow(this.m_tDelayRow[i], bDelayRow && (i == 0 || i == 2 || nState == _STATE_NONE));
      }

      this.ShowWindow(this.m_tArrows[2], nState == _STATE_NONE);
      this.ShowWindow(this.m_tArrows[3], nState == _STATE_NONE);
      // le créateur d'un tournoi lancé peut déclarer forfait un joueur : zone cliquable et titre du cadre
      boolean bForfeit = nState == _STATE_STARTED && bOwner && !ModOnlineCup.IsOver();
      this.ShowWindow(this.m_cMembers, bForfeit);
      String sFrame = nState != _STATE_STARTED ? T("CupOnPlayers") : T(this.m_bBracket ? "CupOnFrameBracket" : "CupOnFrameGroups");
      this.Set(this.m_cPlayersFrame, bForfeit ? sFrame + T("CupOnClickForfeit") : sFrame);
   }

   void RefreshMessages(int nState, boolean bOnline, boolean bBusy) {
      String sLast = "";
      float[] cLast = MenuLeague._RED;
      if (!bOnline) {
         sLast = MenuOnline.NetText();
      } else if (bBusy) {
         int nCmd = ModOnlineCup.m_nCmd;
         sLast = T(nCmd == ModOnlineCup._CP_CREATE ? "CupOnBusyCreate" : (nCmd == ModOnlineCup._CP_JOIN ? "CupOnBusyJoin" : "LeagueOnBusy"));
         cLast = _LIGHT;
      } else {
         sLast = this.m_bBadCode ? T("CupOnErrCode") : ModOnlineCup.ErrorText();
      }

      if (nState == _STATE_NONE) {
         this.Set(this.m_cRound, T("CupOnHelp3"), _LIGHT);
         this.Set(this.m_tMsg[0], T("CupOnHelp1"), _LIGHT);
         this.Set(this.m_tMsg[1], T("CupOnHelp2"), _LIGHT);
      } else if (nState == _STATE_LOBBY) {
         this.Set(this.m_cRound, T("CupOnCount") + ModOnlineCup.m_nMembers + " / " + ModOnlineCup.m_nSize + T("CupOnTeamHint"), _LIGHT);
         this.Set(this.m_tMsg[0], T("CupOnCode") + ModOnlineCup.m_sCode, MenuLeague._GOLD);
         this.Set(this.m_tMsg[1], ModOnlineCup.IsOwner() ? T("CupOnHintOwner") + ModOnlineCup.m_nSize : T("CupOnHintWait"), _LIGHT);
      } else {
         this.RefreshRound();
         this.RefreshMatch();
      }

      this.Set(this.m_tMsg[2], sLast, cLast);
   }

   // tournoi lancé : le tour et son délai, puis mon match (ou ce qui m'attend)
   void RefreshRound() {
      int me = ModOnlineCup.m_nMe;
      if (ModOnlineCup.IsOver()) {
         this.Set(this.m_cRound, T("CupOnChampion") + Name(ModOnlineCup.m_nChampion), MenuLeague._GOLD);
         this.Set(this.m_tMsg[0], ModOnlineCup.m_nChampion == me && me >= 0 ? T("CupOnYouWon") : "", MenuLeague._GOLD);
         return;
      }

      int nLeft = ModOnlineCup.DeadlineLeft();
      String sDeadline = nLeft < 0 ? T("CupOnNoDeadline") : (nLeft > 0 ? T("CupOnDeadline") + ModOnlineLeague.TimeLeftText(nLeft) : T("CupOnDeadlineNow"));
      this.Set(this.m_cRound, MenuOnlineLeague.Fits(this.m_cRound, ModOnlineCup.RoundText(ModOnlineCup.m_nRound) + sDeadline, ModOnlineCup.RoundText(ModOnlineCup.m_nRound)), _LIGHT);
      int nOther = ModOnlineCup.Opponent();
      if (nOther >= 0) {
         this.Set(this.m_tMsg[0], MenuOnlineLeague.Fit(this.m_tMsg[0], T("CupOnMyMatch") + Name(nOther)), MenuLeague._WHITE);
      } else if (!ModOnlineCup.StillIn()) {
         this.Set(this.m_tMsg[0], T("LeagueOnOut"), MenuLeague._RED);
      } else {
         this.Set(this.m_tMsg[0], T("CupOnDone"), MenuLeague._GREEN);
      }
   }

   // deuxième ligne : l'attente de l'adversaire, l'issue de mon dernier match, ou ce que fera « jouer »
   void RefreshMatch() {
      int nOther = ModOnlineCup.Opponent();
      String sOther = Name(nOther);
      int nOtherFlags = nOther >= 0 ? ModOnlineCup.m_tMember[nOther] : 0;
      boolean bStopRecent = System.currentTimeMillis() - ModOnlineCup.m_lFriendStopAt < 10000L;
      String sText = "";
      float[] c = _LIGHT;
      if (ModOnlineCup.m_bWaitFriend) {
         sText = ModLobby.m_bCupRoom ? T("LeagueOnRoomOpen") : T("LeagueOnWaitFriend") + sOther + "...";
         c = MenuLeague._GOLD;
      } else if (bStopRecent && ModOnlineCup.m_sFriendStop.length() > 0) {
         sText = T(ModOnlineCup.m_sFriendStop);
         c = MenuLeague._RED;
      } else if (ModOnlineCup.CanPlay() && (nOtherFlags & ModOnlineLeague._LGM_WAITING) != 0) {
         sText = sOther + T("LeagueOnFriendWaits");
         c = MenuLeague._GREEN;
      } else if (ModOnlineCup.m_bLastFriend) {
         sText = ModOnlineCup.FriendResultText();
         int nResult = ModLobby.MatchResult();
         c = nResult == ModLobby._RESULT_RATED && ModLobby.m_nResDelta > 0 ? MenuLeague._GREEN
            : (nResult == ModLobby._RESULT_RATED && ModLobby.m_nResDelta < 0 ? MenuLeague._RED : _LIGHT);
      } else if (ModOnlineCup.CanPlay()) {
         sText = (nOtherFlags & ModOnlineLeague._LGM_ONLINE) == 0 ? sOther + T("LeagueOnFriendOff") : T("CupOnVsPlayer");
      }

      this.Set(this.m_tMsg[1], MenuOnlineLeague.Fit(this.m_tMsg[1], sText), c);
   }

   // ---------------------------------------------------------------- actions

   void PickTeam() {
      ModOnlineCup.m_bPickTeam = true;
      CoreLogic.m_nNextLevel = -1;
      MenuBackground.SetPlayerType(0);
      ((SoccerMainMenuModule)this.GetModule()).GetUI(2).Reset();
      ((SoccerMainMenuModule)this.GetModule()).ShowUI(2);
   }

   void OnJoin() {
      String sCode = this.m_cCode.m_sEditText.trim().length() == 0 ? "" : ModLobby.CleanCode(this.m_cCode.m_sEditText);
      this.m_bBadCode = sCode == null;
      if (sCode != null) {
         ModOnlineCup.Join(sCode);
      }

      this.Refresh();
   }

   void OnAction1() {
      this.m_bBadCode = false;
      int nState = this.GetState();
      if (nState == _STATE_NONE) {
         ModOnlineCup.Create();
      } else if (nState == _STATE_LOBBY) {
         this.PickTeam();
      } else {
         this.m_bBracket = !this.m_bBracket;
      }

      this.Refresh();
   }

   void OnAction2() {
      int nState = this.GetState();
      if (nState == _STATE_NONE) {
         this.OnJoin();
      } else if (nState == _STATE_STARTED && !ModOnlineCup.m_bWaitFriend && !ModLobby.InRoom()) {
         this.PickTeam(); // l'équipe de mes prochains matchs
      }
   }

   void OnAction3() {
      this.m_bBadCode = false;
      if (this.GetState() == _STATE_NONE) {
         this.PickTeam();
      } else {
         boolean bCloses = this.GetState() == _STATE_LOBBY && ModOnlineCup.IsOwner();
         this.YesNoDialog(DLG_LEAVE, T("CupOnLeaveTitle"), T(bCloses ? "CupOnCloseAsk" : "CupOnLeaveAsk"), null, null);
      }
   }

   void OnAction4() {
      if (this.GetState() == _STATE_STARTED && ModOnlineCup.IsOwner() && !ModOnlineCup.IsOver()) {
         this.YesNoDialog(DLG_SKIP, T("CupOnSkipTitle"), T("CupOnSkipAsk"), null, null);
      }
   }

   void OnOK() {
      int nState = this.GetState();
      if (nState == _STATE_LOBBY && ModOnlineCup.IsOwner()) {
         ModOnlineCup.Start();
      } else if (nState == _STATE_STARTED && ModOnlineCup.m_bWaitFriend) {
         ModOnlineCup.StopWaiting(""); // « annuler »
      } else if (nState == _STATE_STARTED && !ModOnlineCup.IsBusy() && ModOnlineCup.CanPlay()) {
         ModOnlineCup.StartWaiting(); // le match part quand l'adversaire a cliqué aussi
      }

      this.Refresh();
   }

   void OnBack() {
      ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_ONLINE);
   }

   // Clic du créateur dans le cadre de droite : le joueur de la ligne sous le curseur, puis la confirmation
   void OnMembersClick() {
      Vector vCursor = this.GetCursorPos();
      if (vCursor == null || this.GetState() != _STATE_STARTED || !ModOnlineCup.IsOwner() || ModOnlineCup.IsOver()) {
         return;
      }

      for (int r = 0; r < _ROWS; r++) {
         UIStatic cName = this.m_tName[r];
         UIStatic cTeam = this.m_tTeam[r];
         if (cName == null || cTeam == null) {
            continue;
         }

         float fH = cName.GetRealSize().fY;
         float fX0 = cName.GetRealX();
         float fX1 = cTeam.GetRealX() + cTeam.GetRealSize().fX;
         float fY0 = cName.GetRealY() - fH * 0.15F;
         float fY1 = cName.GetRealY() + fH * 1.15F;
         if (vCursor.fX >= fX0 && vCursor.fX <= fX1 && vCursor.fY >= fY0 && vCursor.fY <= fY1) {
            int i = this.m_tRowMember[r];
            if (i >= 0 && i < ModOnlineCup.m_nMembers && (ModOnlineCup.m_tMember[i] & (ModOnlineLeague._LGM_ME | ModOnlineLeague._LGM_LEFT)) == 0) {
               this.m_nForfeitMember = i;
               this.YesNoDialog(DLG_FORFEIT, T("LeagueOnForfeitTitle"), ModOnlineCup.m_tName[i] + T("CupOnForfeitAsk"), null, null);
            }

            return;
         }
      }
   }

   void OnYesFromDlg(int nID) {
      super.OnYesFromDlg(nID);
      if (nID == DLG_LEAVE) {
         ModOnlineCup.Leave();
      } else if (nID == DLG_SKIP) {
         ModOnlineCup.Skip();
      } else if (nID == DLG_FORFEIT && this.m_nForfeitMember >= 0) {
         ModOnlineCup.Forfeit(this.m_nForfeitMember);
         this.m_nForfeitMember = -1;
      }

      this.Refresh();
   }

   void OnUICommand(UIWindow cSender, int nCommand) {
      super.OnUICommand(cSender, nCommand);
      if (cSender.m_sId == null) {
         return;
      }

      String sId = cSender.m_sId;
      if (nCommand == 3 && sId.equals("ID_CODE")) {
         if (this.GetState() == _STATE_NONE && this.m_cCode.m_sEditText.length() > 0) {
            this.OnJoin();
         }

         return;
      }

      if (nCommand != 0) {
         return;
      }

      int nDelta = sId.endsWith("_NEXT") ? 1 : (sId.endsWith("_PREV") ? -1 : 0);
      if (sId.equals("ID_OK")) {
         this.OnOK();
      } else if (sId.equals("ID_CANCEL")) {
         this.OnBack();
      } else if (sId.equals("ID_ACTION1")) {
         this.OnAction1();
      } else if (sId.equals("ID_ACTION2")) {
         this.OnAction2();
      } else if (sId.equals("ID_ACTION3")) {
         this.OnAction3();
      } else if (sId.equals("ID_ACTION4")) {
         this.OnAction4();
      } else if (sId.equals("ID_MEMBERS")) {
         this.OnMembersClick();
      } else if (nDelta != 0 && this.GetState() == _STATE_NONE) {
         if (sId.startsWith("ID_DELAY_")) {
            int n = ModOnlineCup._DELAYS.length;
            ModOnlineCup.m_nDelayIndex = (ModOnlineCup.m_nDelayIndex + nDelta + n) % n;
         } else if (sId.startsWith("ID_HALF_")) {
            int n = CoreLogic._HALF_TIMES.length;
            ModOnlineCup.m_nHalfIndex = (ModOnlineCup.m_nHalfIndex + nDelta + n) % n;
         }

         this.Refresh();
      }
   }

   // ---------------------------------------------------------------- tests sans souris (NetAuto 8 et 9)

   static boolean m_bAutoOpened = false;
   static long m_lAutoNext = 0L;
   static int m_nAutoPlayed = 0;
   static final int _AUTO_MATCHES = 4;

   // NetAuto(8) crée le tournoi et le lance quand NetMatches(n) joueurs y sont ; NetAuto(9) le rejoint (NetCode).
   // Ensuite chaque jeu clique « jouer » sur chacun de ses matchs (NetBot dans le match en ligne), 4 au plus.
   void AutoFrame() {
      int nAuto = ModLobby.m_nAuto;
      long lNow = System.currentTimeMillis();
      if (nAuto != 8 && nAuto != 9 || ModLobby.m_nNet != ModLobby._NET_ONLINE || ModOnlineCup.IsBusy() || lNow < m_lAutoNext
         || ModOnlineCup.m_bFriendMatch || ModNet.IsOnline()) {
         return;
      }

      m_lAutoNext = lNow + 1000L;
      if (!ModOnlineCup.m_bHave) {
         if (nAuto == 8) {
            ModOnlineCup.Create();
         } else {
            ModOnlineCup.Join(ModLobby.m_sAutoCode);
         }
      } else if (!ModOnlineCup.IsStarted()) {
         if (nAuto == 8 && ModOnlineCup.m_nMembers >= ModLobby.m_nAutoMatches) {
            ModOnlineCup.Start();
         }
      } else if (m_nAutoPlayed < _AUTO_MATCHES && !ModOnlineCup.IsOver() && ModOnlineCup.CanPlay() && !ModOnlineCup.m_bWaitFriend
         && !ModLobby.InRoom()) {
         m_nAutoPlayed++;
         // une autre équipe à chaque match, pour le voir dans le journal
         ModLobby.SetMyTeam((ModLobby.m_nMyAnimal + 1) % EAnimals._ANIMALS_COUNT, 0);
         ModOnlineCup.StartWaiting();
      }
   }
}
