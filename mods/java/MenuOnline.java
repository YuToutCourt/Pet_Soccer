// [mod] Écran « en ligne » (ModLobby), voir notes/online.md. Trois états :
// - accueil (hors salon) : la ligne du joueur (rang, Elo, place), le gros bouton vert « partie rapide » (file d'attente
//   d'une partie classée), puis « entre amis » (« rejoindre » le salon dont on tape le code, « créer » un salon) et
//   « plus » (« ligue » : MenuOnlineLeague, « tournoi » : MenuOnlineCup, « regarder ») ; le classement complet est sur le site ;
// - « regarder » : les deux cadres, à droite les parties classées et matchs de ligue en cours ; on en choisit un avec
//   les flèches de la ligne « match », « regarder » (en bas) le charge en spectateur, « retour » ramène à l'accueil ;
// - dans un salon : les deux joueurs et leur équipe, « équipe », « tactique », « prêt » (invité) ou « jouer » (hôte),
//   stade et durée choisis par l'hôte. En partie classée les deux joueurs se mettent prêts et le match part seul.
// L'état vient du réseau : l'écran se relit 5 fois par seconde (Tick). Écran généré par mods/ui/make_online_scr.py.
public class MenuOnline extends SoccerUserInterface {
   static final int _MSG_ROWS = 3;
   static final int _TOP_ROWS = ModLobby._TOP_ROWS;
   static final float _TICK = 0.2F;
   // éléments du haut de l'écran que l'accueil cache ou montre (leurs enfants suivent)
   static final String[] _ROOTS = new String[]{"ID_MENU", "ID_FRAME_ROOM", "ID_FRAME_MATCH", "ID_HOME_STATUS", "ID_HOME_RANKED", "ID_HOME_FRIENDS", "ID_HOME_MORE"};
   UIStatic m_cFrameRoom = null;
   UIStatic m_cFrameMatch = null;
   UIStatic[][] m_tTop = new UIStatic[_TOP_ROWS][2]; // matchs en cours : [ligne][0 = joueurs, 1 = score et Elo]
   UIStatic m_cTopMe = null; // sous la liste des matchs en cours : le match choisi
   UIStatic m_cStatus = null;
   UIStatic m_cCodeLabel = null;
   UIEdit m_cCode = null; // dans un salon : son code, à donner à l'ami
   UIButton m_cAction1 = null;
   UIButton m_cAction2 = null;
   UIButton m_cAction3 = null; // toujours caché (« ligue » est sur l'accueil)
   UIButton m_cAction4 = null; // toujours caché (« regarder » est sur l'accueil)
   UIStatic m_cStadiumLabel = null;
   UIWindow[] m_tTimeRow = new UIWindow[4]; // ligne « durée », cachée hors salon
   // accueil
   UIStatic m_cHomeStatus = null;
   UIStatic m_cHomeMe = null;
   UIButton m_cQuick = null;
   UIStatic[] m_tHomeMsg = new UIStatic[2];
   UIEdit m_cHomeCode = null;
   UIButton m_cHomeJoin = null;
   UIButton m_cHomeCreate = null;
   UIButton m_cHomeLeague = null;
   UIButton m_cHomeCup = null;
   UIButton m_cHomeWatch = null;
   UIWindow[] m_tRoots = new UIWindow[_ROOTS.length];
   java.util.Hashtable m_tHide = new java.util.Hashtable(); // éléments à cacher dans l'état courant
   java.util.Hashtable m_tVisible = new java.util.Hashtable(); // élément -> Boolean, dernier état appliqué
   String m_sLiveSel = null; // code du match choisi dans la liste des matchs en cours
   UIStatic m_cStadium = null;
   UIStatic m_cTime = null;
   UIStatic m_cVs = null;
   UIWindow m_cLogo1 = null;
   UIWindow m_cLogo2 = null;
   UIStatic m_cName1 = null;
   UIStatic m_cName2 = null;
   UIStatic m_cPlayer1 = null;
   UIStatic m_cPlayer2 = null;
   UIStatic m_cReady1 = null;
   UIStatic m_cReady2 = null;
   UIStatic[] m_tMsg = new UIStatic[_MSG_ROWS];
   UIButton m_cOk = null;
   UIButton m_cBack = null;
   java.util.Hashtable m_tShown = new java.util.Hashtable(); // élément -> dernier texte affiché
   int[] m_tLogoShown = new int[]{-2, -2};
   boolean m_bWasInRoom = false;
   boolean m_bBadCode = false; // le code tapé n'a pas 4 lettres

   MenuOnline() {
      super.m_sFiles = new String[]{"data\\menu\\scr\\online640.scr", "data\\menu\\scr\\online.scr", "data\\menu\\scr\\online1024.scr"};
   }

   public void OnInit() {
      super.OnInit();
      this.m_cStatus = (UIStatic)this.GetElem("ID_STATUS");
      this.m_cCode = (UIEdit)this.GetElem("ID_CODE");
      this.m_cCode.m_sForbiddenChars = "\\/~!@#$%^&*_+|{}[]<>?,'\"` .;:-=()0123456789";
      this.m_cAction1 = (UIButton)this.GetElem("ID_ACTION1");
      this.m_cAction2 = (UIButton)this.GetElem("ID_ACTION2");
      this.m_cAction3 = (UIButton)this.GetElem("ID_ACTION3");
      this.m_cAction4 = (UIButton)this.GetElem("ID_ACTION4");
      this.m_cStadiumLabel = (UIStatic)this.GetElem("ID_STADIUM_LABEL");
      this.m_tTimeRow[0] = this.GetElem("ID_TIME_LABEL");
      this.m_tTimeRow[1] = this.GetElem("ID_TIME_PREV");
      this.m_tTimeRow[2] = this.GetElem("ID_TIME_VALUE");
      this.m_tTimeRow[3] = this.GetElem("ID_TIME_NEXT");
      this.m_cFrameRoom = (UIStatic)this.GetElem("ID_FRAME_ROOM");
      this.m_cCodeLabel = (UIStatic)this.GetElem("ID_CODE_LABEL");
      this.m_cHomeStatus = (UIStatic)this.GetElem("ID_HOME_STATUS");
      this.m_cHomeMe = (UIStatic)this.GetElem("ID_HOME_ME");
      this.m_cQuick = (UIButton)this.GetElem("ID_QUICK");
      this.m_tHomeMsg[0] = (UIStatic)this.GetElem("ID_HOME_MSG0");
      this.m_tHomeMsg[1] = (UIStatic)this.GetElem("ID_HOME_MSG1");
      this.m_cHomeCode = (UIEdit)this.GetElem("ID_HOME_CODE");
      this.m_cHomeCode.m_sForbiddenChars = this.m_cCode.m_sForbiddenChars;
      this.m_cHomeJoin = (UIButton)this.GetElem("ID_HOME_JOIN");
      this.m_cHomeCreate = (UIButton)this.GetElem("ID_HOME_CREATE");
      this.m_cHomeLeague = (UIButton)this.GetElem("ID_HOME_LEAGUE");
      this.m_cHomeCup = (UIButton)this.GetElem("ID_HOME_CUP");
      this.m_cHomeWatch = (UIButton)this.GetElem("ID_HOME_WATCH");

      for (int i = 0; i < _ROOTS.length; i++) {
         this.m_tRoots[i] = this.GetElem(_ROOTS[i]);
      }

      this.m_tVisible.clear();
      this.m_cStadium = (UIStatic)this.GetElem("ID_STADIUM_VALUE");
      this.m_cTime = (UIStatic)this.GetElem("ID_TIME_VALUE");
      this.m_cVs = (UIStatic)this.GetElem("ID_VS");
      this.m_cLogo1 = this.GetElem("ID_LOGO_1");
      this.m_cLogo2 = this.GetElem("ID_LOGO_2");
      this.m_cName1 = (UIStatic)this.GetElem("ID_NAME_1");
      this.m_cName2 = (UIStatic)this.GetElem("ID_NAME_2");
      this.m_cPlayer1 = (UIStatic)this.GetElem("ID_PLAYER_1");
      this.m_cPlayer2 = (UIStatic)this.GetElem("ID_PLAYER_2");
      this.m_cReady1 = (UIStatic)this.GetElem("ID_READY_1");
      this.m_cReady2 = (UIStatic)this.GetElem("ID_READY_2");

      for (int i = 0; i < _MSG_ROWS; i++) {
         this.m_tMsg[i] = (UIStatic)this.GetElem("ID_MSG" + i);
      }

      this.m_cFrameMatch = (UIStatic)this.GetElem("ID_FRAME_MATCH");

      for (int i = 0; i < _TOP_ROWS; i++) {
         this.m_tTop[i][0] = (UIStatic)this.GetElem("ID_TOP" + i + "_NAME");
         this.m_tTop[i][1] = (UIStatic)this.GetElem("ID_TOP" + i + "_ELO");
      }

      this.m_cTopMe = (UIStatic)this.GetElem("ID_TOP_ME");
      this.m_cOk = (UIButton)this.GetElem("ID_OK");
      this.m_cBack = (UIButton)this.GetElem("ID_CANCEL");
      this.AddToSlideIn(this.m_cOk);
      this.AddToSlideIn(this.m_cBack);
      this.AddToSlideIn(this.m_cQuick);
      // l'écran vient d'être (re)chargé : rien n'est encore affiché
      this.m_tShown.clear();
      this.m_tLogoShown[0] = -2;
      this.m_tLogoShown[1] = -2;
      this.m_bWasInRoom = false;
   }

   public void Show() {
      ModLobby.m_cMenuModule = (SoccerMainMenuModule)this.GetModule();
      ModLobby.OnScreenShown();
      this.m_bBadCode = false;
      this.Refresh();
      super.m_sTitle = "";
      this.CenterCursor();
      super.Show();
      this.m_tVisible.clear(); // l'écran montré, chaque élément reprend l'état voulu
      this.Refresh();
      this.DisableCallMethod("Tick");
      this.CallMethodEvery("Tick", _TICK);
   }

   public void Hide() {
      this.DisableCallMethod("Tick");
      super.Hide();
   }

   // L'état du salon change sans que le joueur ne clique : on le relit régulièrement
   void Tick() {
      // tests de la ligue en ligne sans souris (NetAuto 5 et 6) : droit à l'écran de la ligue
      if ((ModLobby.m_nAuto == 8 || ModLobby.m_nAuto == 9) && !MenuOnlineCup.m_bAutoOpened && ModLobby.m_nNet == ModLobby._NET_ONLINE) {
         // tests sans souris : écran du tournoi en ligne (MenuOnlineCup.AutoFrame)
         MenuOnlineCup.m_bAutoOpened = true;
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_ONLINE_CUP);
         return;
      }

      if ((ModLobby.m_nAuto == 5 || ModLobby.m_nAuto == 6) && !MenuOnlineLeague.m_bAutoOpened && ModLobby.m_nNet == ModLobby._NET_ONLINE) {
         long lNow = System.currentTimeMillis();
         if (MenuOnlineLeague.m_lAutoNext == 0L) {
            MenuOnlineLeague.m_lAutoNext = lNow + 4000L; // le temps de voir cet écran
         }

         if (lNow < MenuOnlineLeague.m_lAutoNext) {
            this.Refresh();
            return;
         }

         MenuOnlineLeague.m_bAutoOpened = true;
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_ONLINE_LEAGUE);
         return;
      }

      // salon d'un match de la ligue en ligne : il ne se joue que depuis l'écran de la ligue, avec les équipes de la ligue
      if (ModLobby.m_bLeagueRoom && !ModNet.IsOnline()) {
         ModLobby.StopLeague();
      }

      ModLobby.AutoMenuFrame();
      if (ModLobby.GuestCheckStart() || ModLobby.SpectatorCheckStart()) {
         return; // le match se charge
      }

      if (ModLobby.m_bRanked && ModLobby.CanStart()) {
         ModLobby.HostStart(); // partie classée : les deux joueurs sont prêts
         return;
      }

      this.Refresh();
   }

   // ---------------------------------------------------------------- affichage

   // SetText seulement quand le texte change : l'écran est relu 5 fois par seconde
   void Set(UIStatic cWnd, String sText) {
      if (cWnd != null && !sText.equals(this.m_tShown.get(cWnd))) {
         this.m_tShown.put(cWnd, sText);
         cWnd.SetText(sText);
      }
   }

   void SetMsg(int i, String sText, float r, float g, float b) {
      this.SetLine(this.m_tMsg[i], sText, r, g, b);
   }

   void SetLine(UIStatic cWnd, String sText, float r, float g, float b) {
      if (cWnd != null && !sText.equals(this.m_tShown.get(cWnd))) {
         cWnd.SetTextColor(r, g, b);
      }

      this.Set(cWnd, sText);
   }

   void SetLogo(int nSlot, UIWindow cWnd, int nAnimal) {
      if (cWnd == null || this.m_tLogoShown[nSlot] == nAnimal) {
         return;
      }

      this.m_tLogoShown[nSlot] = nAnimal;
      if (nAnimal < 0) {
         cWnd.SetTextureAlpha(0.0F);
      } else {
         cWnd.SetTexture(ETeams.GetTeamData(nAnimal).m_cLogo);
         cWnd.SetTextureAlpha(1.0F);
      }
   }

   void SetDisabled(UIButton cButton, boolean bDisabled) {
      if (cButton != null) {
         cButton.SetDisabled(bDisabled);
      }
   }

   static String T(String sKey) {
      return Text.Get("&" + sKey + "&");
   }

   static String TeamName(int nAnimal) {
      return nAnimal >= 0 && nAnimal < EAnimals._ANIMALS_COUNT ? ETeams.GetTeamData(nAnimal).m_sName.toLowerCase() : "";
   }

   // « yu  1024 » : le nom d'un joueur et son Elo en ligne, s'il est connu
   static String WithElo(String sName, int nElo) {
      return nElo > 0 && sName.length() > 0 ? sName + "  " + nElo : sName;
   }

   static String NetText() {
      switch (ModLobby.m_nNet) {
         case ModLobby._NET_ONLINE:
            return T("OnlineNetOnline") + (ModLobby.m_nOnline > 1 ? ", " + ModLobby.m_nOnline + T("OnlineCount") : "");
         case ModLobby._NET_UNREACHABLE:
            return T("OnlineNetUnreachable");
         case ModLobby._NET_BAD_PROTO:
            return T("OnlineNetBadProto");
         case ModLobby._NET_FULL:
            return T("OnlineNetFull");
         case ModLobby._NET_MODIFIED:
            return T("OnlineNetModified") + ModLobby.ModifiedFiles();
         case ModLobby._NET_FAILED:
         case ModLobby._NET_OFF:
            return T("OnlineNetFailed");
         default:
            return T("OnlineNetConnecting");
      }
   }

   void Refresh() {
      boolean bOnline = ModLobby.m_nNet == ModLobby._NET_ONLINE;
      boolean bRoom = ModLobby.InRoom();
      boolean bHost = ModLobby.IsHost();
      boolean bLive = !bRoom && ModLobby.m_bLiveView;
      this.SetStatus(this.m_cStatus, bOnline);
      this.SetStatus(this.m_cHomeStatus, bOnline);

      // Le champ du code du salon : il montre le code à donner à l'ami
      if (bRoom != this.m_bWasInRoom) {
         this.m_bWasInRoom = bRoom;
         this.m_cCode.SetCheck(false);
         this.m_cCode.SetDisabled(false);
         // une partie classée n'a pas de code à donner : on n'y entre que par la file d'attente
         this.m_cCode.SetText(bRoom && !ModLobby.m_bRanked ? ModLobby.m_sRoom : "");
         this.m_cCode.SetDisabled(true);
      }

      this.ApplyVisibility(!bRoom && !bLive, bLive);
      this.Set(this.m_cFrameRoom, T(bLive ? "OnlineWatch" : "OnlineFrameRoom"));
      this.Set(this.m_cFrameMatch, T(bLive ? "OnlineFrameLive" : "OnlineFrameMatch"));
      this.Set(this.m_cStadiumLabel, T(bLive ? "OnlineLiveMatch" : "OnlineStadium"));
      if (bLive) {
         this.RefreshLive();
      } else {
         for (int i = 0; i < _TOP_ROWS; i++) {
            this.Set(this.m_tTop[i][0], "");
            this.Set(this.m_tTop[i][1], "");
         }

         this.Set(this.m_cTopMe, "");
      }

      if (bRoom) {
         this.RefreshRoom(bOnline, bHost);
      } else {
         this.RefreshLobby(bOnline, bLive);
      }
   }

   void SetStatus(UIStatic cWnd, boolean bOnline) {
      this.Set(cWnd, this.NetText());
      if (cWnd != null) {
         if (bOnline) {
            cWnd.SetTextColor(0.4F, 1.0F, 0.4F);
         } else if (ModLobby.m_nNet == ModLobby._NET_CONNECTING) {
            cWnd.SetTextColor(0.85F, 0.85F, 0.85F);
         } else {
            cWnd.SetTextColor(1.0F, 0.45F, 0.45F);
         }
      }
   }

   // L'accueil remplace les deux cadres (salon et match) ; en « regarder », le cadre de gauche ne garde que l'état du
   // serveur et la ligne « match » ; dans un salon, « ligue » et « regarder » restent cachés.
   void ApplyVisibility(boolean bHome, boolean bLive) {
      this.m_tHide.clear();
      if (bHome) {
         this.HideElem(this.m_cFrameRoom);
         this.HideElem(this.m_cFrameMatch);
         this.HideElem(this.m_cOk);
      } else {
         for (int i = 3; i < _ROOTS.length; i++) {
            this.HideElem(this.m_tRoots[i]);
         }

         this.HideElem(this.m_cAction3);
         this.HideElem(this.m_cAction4);
         if (bLive) {
            this.HideElem(this.m_cCodeLabel);
            this.HideElem(this.m_cCode);
            this.HideElem(this.m_cAction1);
            this.HideElem(this.m_cAction2);

            for (int i = 0; i < this.m_tTimeRow.length; i++) {
               this.HideElem(this.m_tTimeRow[i]);
            }
         }
      }

      for (int i = 0; i < this.m_tRoots.length; i++) {
         this.ApplyVisible(this.m_tRoots[i], true);
      }
   }

   void HideElem(UIWindow cWnd) {
      if (cWnd != null) {
         this.m_tHide.put(cWnd, cWnd);
      }
   }

   // Show / Hide seulement quand l'état change, pour l'élément et tous ses enfants
   void ApplyVisible(UIWindow cWnd, boolean bParent) {
      if (cWnd == null) {
         return;
      }

      boolean bVisible = bParent && !this.m_tHide.containsKey(cWnd);
      Boolean cState = bVisible ? Boolean.TRUE : Boolean.FALSE;
      if (!cState.equals(this.m_tVisible.get(cWnd))) {
         this.m_tVisible.put(cWnd, cState);
         if (bVisible) {
            cWnd.Show();
         } else {
            cWnd.Hide();
         }
      }

      for (int i = 0; i < cWnd.m_vChildWindows.size(); i++) {
         this.ApplyVisible((UIWindow)cWnd.m_vChildWindows.elementAt(i), bVisible);
      }
   }

   // Ma ligne, au-dessus de « partie rapide » : « yu : Argent 2, 724 Elo, rang 2 sur 12 »
   void RefreshMe() {
      String sMe = "";
      if (ModLobby.m_nNet == ModLobby._NET_ONLINE && ModLobby.m_nMyElo > 0) {
         int nRank = ModElo.GetRankIndex(ModLobby.m_nMyElo);
         sMe = ModLobby.ShownName() + " : " + ModElo.GetRankLabel(ModLobby.m_nMyElo) + ", " + ModLobby.m_nMyElo + " Elo, ";
         if (ModLobby.m_bTopKnown && ModLobby.m_nMyRank > 0) {
            sMe = sMe + T("OnlineRank") + ModLobby.m_nMyRank + T("OnlineOf") + ModLobby.m_nTopTotal;
         } else {
            sMe = sMe + T("OnlineUnranked");
         }

         if (this.m_cHomeMe != null) {
            ModElo.SetRankColor(this.m_cHomeMe, nRank);
         }
      }

      this.Set(this.m_cHomeMe, sMe);
   }

   // hors salon : l'accueil, ou la liste des matchs en cours (bLive)
   void RefreshLobby(boolean bOnline, boolean bLive) {
      boolean bBusy = ModLobby.m_nWant != ModLobby._WANT_NONE;
      boolean bQueue = ModLobby.m_nWant == ModLobby._WANT_QUEUE;
      boolean bWatch = ModLobby.IsWatching();
      this.RefreshMe();
      this.SetDisabled(this.m_cQuick, !bOnline || bBusy);
      this.SetDisabled(this.m_cHomeJoin, !bOnline || bBusy);
      this.SetDisabled(this.m_cHomeCreate, !bOnline || bBusy);
      this.SetDisabled(this.m_cHomeLeague, bBusy);
      this.SetDisabled(this.m_cHomeCup, bBusy);
      this.SetDisabled(this.m_cHomeWatch, bBusy);
      this.Set(this.m_cOk, T("OnlineWatch"));
      this.SetDisabled(this.m_cOk, !bOnline || bBusy || this.LiveIndex() < 0);
      this.Set(this.m_cBack, T(bQueue || bWatch ? "OnlineCancel" : "MenuBack"));
      int nSel = this.LiveIndex();
      this.Set(this.m_cStadium, bLive && nSel >= 0 ? nSel + 1 + " / " + ModLobby.m_nLiveCount : "-");
      this.Set(this.m_cTime, "-");
      this.SetLogo(0, this.m_cLogo1, -1);
      this.SetLogo(1, this.m_cLogo2, -1);
      this.Set(this.m_cVs, "");
      this.Set(this.m_cName1, "");
      this.Set(this.m_cName2, "");
      this.Set(this.m_cPlayer1, "");
      this.Set(this.m_cPlayer2, "");
      this.Set(this.m_cReady1, "");
      this.Set(this.m_cReady2, "");
      String sError = "";
      if (this.m_bBadCode) {
         sError = T("OnlineErrCode");
      } else if (ModLobby.m_nWant == ModLobby._WANT_CREATE) {
         sError = T("OnlineCreating");
      } else if (ModLobby.m_nWant == ModLobby._WANT_JOIN) {
         sError = T("OnlineJoining");
      } else if (bWatch) {
         // « Match de yu contre bob : chargement » une fois le serveur d'accord
         sError = ModLobby.m_bWatching ? T("OnlineWatchMatch") + ModLobby.m_sWatchHost + T("OnlineWatchVs") + ModLobby.m_sWatchGuest + T("OnlineWatchLoading") : T("OnlineWatchJoining");
      } else if (bQueue && System.currentTimeMillis() < ModLobby.m_lPeerDodgedUntil) {
         sError = T("OnlinePeerDodged"); // l'adversaire a quitté le salon classé : on cherche de nouveau
      } else if (bQueue) {
         sError = T("OnlineSearching");
         // l'écart d'Elo accepté par le serveur grandit avec l'attente : « Adversaire cherché : Elo 900 à 1100 »
         int nRange = ModLobby.m_nQueueRange / 10 * 10;
         if (ModLobby.m_bQueued && nRange > 0 && ModLobby.m_nMyElo > 0) {
            int nLow = ModLobby.m_nMyElo - nRange;
            sError = nLow > 0 ? T("OnlineSearchElo") + nLow + T("OnlineSearchTo") + (ModLobby.m_nMyElo + nRange) : T("OnlineSearchAny");
         }
      } else {
         switch (ModLobby.m_nOut) {
            case ModLobby._OUT_UNKNOWN_CODE:
               sError = T("OnlineErrUnknown");
               break;
            case ModLobby._OUT_FULL:
               sError = T("OnlineErrFull");
               break;
            case ModLobby._OUT_VERSION:
               sError = T("OnlineErrVersion");
               break;
            case ModLobby._OUT_CLOSED:
               sError = T("OnlineErrClosed");
               break;
            case ModLobby._OUT_NO_ROOM:
               sError = T("OnlineErrNoRoom");
               break;
            case ModLobby._OUT_WATCH_GONE:
               sError = T("OnlineWatchGone");
               break;
            case ModLobby._OUT_WATCH_FULL:
               sError = T("OnlineWatchFull");
               break;
            case ModLobby._OUT_DODGED:
               sError = ModLobby.DodgeText();
         }
      }

      if (!bLive) {
         // sous « partie rapide » : ce qu'elle fait, ou ce qui est en cours ; puis l'erreur ou le dernier résultat
         boolean bProgress = bBusy && !this.m_bBadCode;
         this.SetLine(this.m_tHomeMsg[0], bProgress ? sError : T("OnlineHelp2"), 0.85F, 0.85F, 0.85F);
         if (bProgress || sError.length() == 0 && ModLobby.ResultText().length() > 0) {
            this.Set(this.m_tHomeMsg[1], bProgress ? "" : ModLobby.ResultText());
            if (this.m_tHomeMsg[1] != null && !bProgress) {
               ModLobby.SetResultColor(this.m_tHomeMsg[1]);
            }
         } else {
            this.SetLine(this.m_tHomeMsg[1], sError, 1.0F, 0.45F, 0.45F);
         }

         return;
      }

      this.SetMsg(0, T("OnlineLiveHelp1"), 0.85F, 0.85F, 0.85F);
      this.SetMsg(1, T("OnlineLiveHelp2"), 0.85F, 0.85F, 0.85F);
      if (bBusy && !this.m_bBadCode) {
         this.SetMsg(2, sError, 0.85F, 0.85F, 0.85F);
      } else if (sError.length() == 0 && ModLobby.ResultText().length() > 0) {
         this.SetResultMsg(); // rien à signaler : l'issue du dernier match classé de cette session
      } else {
         this.SetMsg(2, sError, 1.0F, 0.45F, 0.45F);
      }
   }

   // Matchs en cours, à la place du classement : « yu - bob » à gauche, « 2-1   1012 Elo » (ou « ligue ») à droite.
   // Le match choisi est en jaune.
   void RefreshLive() {
      boolean bKnown = ModLobby.m_bLiveKnown && ModLobby.m_nNet == ModLobby._NET_ONLINE;
      int nSel = this.LiveIndex();

      for (int i = 0; i < _TOP_ROWS; i++) {
         String sName = "";
         String sInfo = "";
         if (bKnown && i < ModLobby.m_nLiveCount) {
            int[] t = ModLobby.m_tLiveInfo[i];
            sName = ModLobby.m_tLiveHost[i] + " - " + ModLobby.m_tLiveGuest[i];
            sInfo = t[4] + "-" + t[5] + "   " + ((t[7] & 1) != 0 ? T("OnlineLeagueTag") : (t[0] + t[1]) / 2 + " Elo");
            float fG = i == nSel ? 0.82F : 1.0F;
            float fB = i == nSel ? 0.25F : 1.0F;

            for (int k = 0; k < 2; k++) {
               if (this.m_tTop[i][k] != null) {
                  this.m_tTop[i][k].SetTextColor(1.0F, fG, fB);
               }
            }
         } else if (bKnown && i == 0) {
            sName = T("OnlineLiveEmpty");
            if (this.m_tTop[i][0] != null) {
               this.m_tTop[i][0].SetTextColor(0.85F, 0.85F, 0.85F);
            }
         }

         this.Set(this.m_tTop[i][0], sName);
         this.Set(this.m_tTop[i][1], sInfo);
      }

      // sous la liste : les équipes du match choisi et ses spectateurs
      String sSel = "";
      if (bKnown && nSel >= 0) {
         int[] t = ModLobby.m_tLiveInfo[nSel];
         sSel = TeamName(t[2]) + " - " + TeamName(t[3]) + (t[6] > 0 ? ", " + t[6] + ModLang.Plural(t[6], "OnlineSpec") : "");
         if (this.m_cTopMe != null) {
            this.m_cTopMe.SetTextColor(1.0F, 0.82F, 0.25F);
         }
      }

      this.Set(this.m_cTopMe, sSel);
   }

   // Place du match choisi dans la liste, -1 si la liste est vide. Le choix suit son code quand la liste change.
   int LiveIndex() {
      if (!ModLobby.m_bLiveKnown || ModLobby.m_nLiveCount == 0) {
         return -1;
      }

      for (int i = 0; i < ModLobby.m_nLiveCount; i++) {
         if (ModLobby.m_tLiveCode[i].equals(this.m_sLiveSel)) {
            return i;
         }
      }

      this.m_sLiveSel = ModLobby.m_tLiveCode[0];
      return 0;
   }

   void NextLive(int nDelta) {
      int nSel = this.LiveIndex();
      if (nSel < 0) {
         return;
      }

      int nCount = ModLobby.m_nLiveCount;
      this.m_sLiveSel = ModLobby.m_tLiveCode[((nSel + nDelta) % nCount + nCount) % nCount];
   }

   // « regarder » (accueil) / « retour » : l'accueil ou la liste des matchs en cours (lignes recolorées par RefreshLive)
   void ToggleLive() {
      ModLobby.m_bLiveView = !ModLobby.m_bLiveView;
      ModLobby.m_lNextLive = 0L;
      ModLobby.m_lNextTop = 0L;
      this.m_tShown.clear(); // couleurs et textes à refaire
      this.Refresh();
   }

   // Dernière ligne de message : « Victoire 2-1 : +24 Elo », en vert, rouge ou gris
   void SetResultMsg() {
      this.Set(this.m_tMsg[2], ModLobby.ResultText());
      if (this.m_tMsg[2] != null) {
         ModLobby.SetResultColor(this.m_tMsg[2]);
      }
   }

   // dans un salon : à gauche l'hôte, à droite l'invité
   void RefreshRoom(boolean bOnline, boolean bHost) {
      String sMe = ModLobby.ShownName() + T("OnlineYou");
      boolean bPeer = ModLobby.m_bPeerHere;
      boolean bPeerTeam = bPeer && ModLobby.m_bPeerState && ModLobby.IsValidTeam(ModLobby.m_nPeerAnimal, ModLobby.m_nPeerClothes);
      int nHostAnimal = bHost ? ModLobby.m_nMyAnimal : (bPeerTeam ? ModLobby.m_nPeerAnimal : -1);
      int nGuestAnimal = bHost ? (bPeerTeam ? ModLobby.m_nPeerAnimal : -1) : ModLobby.m_nMyAnimal;
      boolean bRanked = ModLobby.m_bRanked;
      boolean bGuestReady = bHost ? bPeer && ModLobby.m_bPeerReady : ModLobby.m_bReady;
      boolean bGuestHere = !bHost || bPeer;
      // en partie classée l'hôte aussi se met prêt
      boolean bHostReady = bHost ? ModLobby.m_bReady : bPeer && ModLobby.m_bPeerReady;
      String sMeElo = WithElo(sMe, ModLobby.m_nMyElo);
      String sPeerElo = WithElo(ModLobby.m_sPeerName, ModLobby.m_nPeerElo);
      this.Set(this.m_cVs, T("SurvivalVs"));
      this.SetLogo(0, this.m_cLogo1, nHostAnimal);
      this.SetLogo(1, this.m_cLogo2, nGuestAnimal);
      this.Set(this.m_cName1, TeamName(nHostAnimal));
      this.Set(this.m_cName2, TeamName(nGuestAnimal));
      this.Set(this.m_cPlayer1, bHost ? sMeElo : sPeerElo);
      this.Set(this.m_cPlayer2, bHost ? sPeerElo : sMeElo);
      this.Set(this.m_cReady1, !bRanked ? T("OnlineHost") : (!bHost && !bPeer ? "" : T(bHostReady ? "OnlineReady" : "OnlineNotReady")));
      this.Set(this.m_cReady2, !bGuestHere ? "" : T(bGuestReady ? "OnlineReady" : "OnlineNotReady"));
      if (this.m_cReady1 != null) {
         if (bRanked && bHostReady) {
            this.m_cReady1.SetTextColor(0.4F, 1.0F, 0.4F);
         } else {
            this.m_cReady1.SetTextColor(bRanked ? 0.85F : 1.0F, bRanked ? 0.85F : 1.0F, bRanked ? 0.85F : 1.0F);
         }
      }

      if (this.m_cReady2 != null) {
         if (bGuestReady) {
            this.m_cReady2.SetTextColor(0.4F, 1.0F, 0.4F);
         } else {
            this.m_cReady2.SetTextColor(0.85F, 0.85F, 0.85F);
         }
      }

      // stade et durée : choisis par l'hôte, connus de l'invité dès le premier état reçu
      boolean bSettings = bHost || bPeer && ModLobby.m_bPeerState;
      int nLevel = ModLobby.GetLevel();
      String sStadium = bSettings && nLevel >= 0 && nLevel < ModLobby._LEVELS ? ETeams.GetTeamData(nLevel).m_sNameAbr : "-";
      this.Set(this.m_cStadium, bSettings && ModLobby.IsRandomLevel() ? T("OnlineRandom") : sStadium);
      this.Set(this.m_cTime, bSettings ? "2 x " + ModLobby.GetHalfSeconds() / 60 + T("OnlineMinutes") : "-");

      this.Set(this.m_cAction1, T("OnlineTeam"));
      this.Set(this.m_cAction2, T("OnlineTactics"));
      // prêt = choix arrêtés : on repasse à « pas prêt » pour changer d'équipe ou de tactique. Compte à rebours de la
      // partie classée fini : plus rien ne change, le match part.
      boolean bTimeUp = bRanked && ModLobby.CountdownOver();
      boolean bLocked = (!bHost || bRanked) && ModLobby.m_bReady || bTimeUp;
      this.SetDisabled(this.m_cAction1, bLocked);
      this.SetDisabled(this.m_cAction2, bLocked);
      this.Set(this.m_cBack, T("OnlineLeave"));
      // « Partie classée, 2 spectateurs » : l'hôte voit qui regarde (le serveur ne le dit qu'à lui)
      int nSpec = bHost ? ModLobby.m_nSpectators : 0;
      String sSpec = nSpec > 0 ? ", " + nSpec + ModLang.Plural(nSpec, "OnlineSpec") : "";
      // « Partie classée - départ dans 42 s »
      int nLeft = bRanked ? ModLobby.CountdownLeft() : -1;
      String sLeft = nLeft >= 0 ? T("OnlineCountdown") + nLeft + " s" : "";
      this.SetMsg(0, (bRanked ? T("OnlineRankedRoom") + sLeft : T("OnlineRoomCode") + ModLobby.m_sRoom) + sSpec, 1.0F, 0.82F, 0.25F);
      boolean bHostBusy = !bHost && bPeer && ModLobby.m_bPeerState && ModLobby.m_nPeerMatchId != 0;
      if (bRanked) {
         this.Set(this.m_cOk, T(ModLobby.m_bReady ? "OnlineNotReady" : "OnlineReady"));
         this.SetDisabled(this.m_cOk, !bOnline || bHostBusy || bTimeUp);
         if (bHostBusy) {
            this.SetMsg(1, T("OnlineHostBusy"), 0.85F, 0.85F, 0.85F);
         } else if (bHostReady && bGuestReady) {
            this.SetMsg(1, T("OnlineRankedGo"), 0.4F, 1.0F, 0.4F);
         } else if (ModLobby.m_bReady) {
            this.SetMsg(1, T("OnlineRankedWait"), 0.4F, 1.0F, 0.4F);
         } else {
            this.SetMsg(1, T("OnlineGuestHint"), 0.85F, 0.85F, 0.85F);
         }
      } else if (bHost) {
         this.Set(this.m_cOk, T("OnlinePlay"));
         this.SetDisabled(this.m_cOk, !ModLobby.CanStart());
         if (!bPeer) {
            this.SetMsg(1, T("OnlineWaitPeer"), 0.85F, 0.85F, 0.85F);
         } else if (!ModLobby.CanStart()) {
            this.SetMsg(1, T("OnlineWaitReady"), 0.85F, 0.85F, 0.85F);
         } else {
            this.SetMsg(1, T("OnlineAllReady"), 0.4F, 1.0F, 0.4F);
         }
      } else {
         this.Set(this.m_cOk, T(ModLobby.m_bReady ? "OnlineNotReady" : "OnlineReady"));
         this.SetDisabled(this.m_cOk, !bOnline || bHostBusy);
         if (bHostBusy) {
            this.SetMsg(1, T("OnlineHostBusy"), 0.85F, 0.85F, 0.85F);
         } else if (ModLobby.m_bReady) {
            this.SetMsg(1, T("OnlineWaitHost"), 0.4F, 1.0F, 0.4F);
         } else {
            this.SetMsg(1, T("OnlineGuestHint"), 0.85F, 0.85F, 0.85F);
         }
      }

      if (bOnline && nLeft >= 0) {
         this.SetMsg(2, T("OnlineDodgeWarn"), 1.0F, 0.45F, 0.45F); // avant le premier match, quitter coûte de l'Elo
      } else if (bOnline) {
         this.SetResultMsg(); // l'issue du dernier match classé, s'il y en a un
      } else {
         this.SetMsg(2, this.NetText(), 1.0F, 0.45F, 0.45F);
      }
   }

   // ---------------------------------------------------------------- actions

   void OnJoin() {
      String sCode = ModLobby.CleanCode(this.m_cHomeCode.m_sEditText);
      this.m_bBadCode = sCode == null;
      if (sCode != null) {
         ModLobby.Join(sCode);
      }

      this.Refresh();
   }

   void OnAction1() {
      if (!ModLobby.InRoom()) {
         this.m_bBadCode = false;
         ModLobby.Create();
         this.Refresh();
      } else {
         // choix de l'équipe et de la tenue, avec les écrans du match simple ; retour ici par MenuChooseTeamColors.OnOK
         if (ModLobby.m_bRanked && ModLobby.CountdownOver()) {
            return; // le match part : plus de changement d'équipe
         }

         ModLobby.SetReady(false);
         CoreLogic.m_nNextLevel = -1;
         MenuBackground.SetPlayerType(0);
         ((SoccerMainMenuModule)this.GetModule()).GetUI(2).Reset();
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(2);
      }
   }

   void OnAction2() {
      if (!ModLobby.InRoom()) {
         this.OnJoin();
      } else if (!ModLobby.m_bRanked || !ModLobby.CountdownOver()) {
         ModLobby.SetReady(false);
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_TACTICS);
      }
   }

   void OnOK() {
      if (!ModLobby.InRoom() && ModLobby.m_bLiveView) {
         int nSel = this.LiveIndex();
         if (nSel >= 0 && ModLobby.m_nWant == ModLobby._WANT_NONE) {
            this.m_bBadCode = false;
            ModLobby.Watch(ModLobby.m_tLiveCode[nSel]); // le match se charge quand l'état de l'hôte arrive (Tick)
         }

         this.Refresh();
      } else if (!ModLobby.InRoom()) {
         this.Refresh(); // accueil : « partie rapide » est ID_QUICK
      } else if (ModLobby.IsHost() && !ModLobby.m_bRanked) {
         ModLobby.HostStart();
      } else if (ModLobby.m_bRanked && ModLobby.CountdownOver()) {
         this.Refresh(); // compte à rebours fini : prêt d'office, on ne revient plus en arrière
      } else {
         ModLobby.SetReady(!ModLobby.m_bReady);
         this.Refresh();
      }
   }

   void OnBack() {
      if (ModLobby.InRoom() || ModLobby.m_nWant == ModLobby._WANT_QUEUE || ModLobby.IsWatching()) {
         ModLobby.Leave(); // quitte le salon, la file d'attente, ou le match qu'on allait regarder
         this.Refresh();
      } else if (ModLobby.m_bLiveView) {
         this.ToggleLive(); // retour à l'accueil
      } else {
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(0); // MenuMain.Show ferme la liaison au serveur
      }
   }

   void OnUICommand(UIWindow cSender, int nCommand) {
      super.OnUICommand(cSender, nCommand);
      if (cSender.m_sId == null) {
         return;
      }

      String sId = cSender.m_sId;
      // Entrée dans le champ du code = « rejoindre »
      if (nCommand == 3 && sId.equals("ID_HOME_CODE")) {
         if (!ModLobby.InRoom() && this.m_cHomeCode.m_sEditText.length() > 0) {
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
      } else if (sId.equals("ID_QUICK") && !ModLobby.InRoom() && ModLobby.m_nWant == ModLobby._WANT_NONE) {
         this.m_bBadCode = false;
         ModLobby.Queue(); // partie rapide
         this.Refresh();
      } else if (sId.equals("ID_HOME_CREATE") && !ModLobby.InRoom() && ModLobby.m_nWant == ModLobby._WANT_NONE) {
         this.m_bBadCode = false;
         ModLobby.Create();
         this.Refresh();
      } else if (sId.equals("ID_HOME_JOIN") && !ModLobby.InRoom() && ModLobby.m_nWant == ModLobby._WANT_NONE) {
         this.OnJoin();
      } else if (sId.equals("ID_HOME_LEAGUE") && !ModLobby.InRoom() && ModLobby.m_nWant == ModLobby._WANT_NONE) {
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_ONLINE_LEAGUE);
      } else if (sId.equals("ID_HOME_CUP") && !ModLobby.InRoom() && ModLobby.m_nWant == ModLobby._WANT_NONE) {
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_ONLINE_CUP);
      } else if (sId.equals("ID_HOME_WATCH") && !ModLobby.InRoom() && ModLobby.m_nWant == ModLobby._WANT_NONE) {
         this.ToggleLive();
      } else if (sId.equals("ID_ACTION1")) {
         this.OnAction1();
      } else if (sId.equals("ID_ACTION2")) {
         this.OnAction2();
      } else if (sId.startsWith("ID_STADIUM_") && nDelta != 0 && !ModLobby.InRoom()) {
         this.NextLive(nDelta); // hors salon, la ligne « stade » choisit le match à regarder
         this.Refresh();
      } else if (sId.startsWith("ID_STADIUM_") && nDelta != 0) {
         ModLobby.NextLevel(nDelta);
         this.Refresh();
      } else if (sId.startsWith("ID_TIME_") && nDelta != 0) {
         ModLobby.NextHalf(nDelta);
         this.Refresh();
      }
   }
}
