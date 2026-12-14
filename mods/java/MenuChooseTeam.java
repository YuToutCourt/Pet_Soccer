public class MenuChooseTeam extends SoccerUserInterface {
   static final String CHOOSE_TEAM_BACK = "ID_BACK";
   static final String CHOOSE_TEAM_OK = "ID_OK";
   static final String CHOOSE_TEAM_PREV = "ID_PREV";
   static final String CHOOSE_TEAM_NEXT = "ID_NEXT";
   static final int CHOOSE_TEAM_BACK_ID = 100;
   static final int CHOOSE_TEAM_OK_ID = 101;
   static final int CHOOSE_TEAM_NEXT_ID = 102;
   static final int CHOOSE_TEAM_PREV_ID = 103;
   static final int MENU_EXTRA_ID = 4;
   static final int MENU_LOADLEVEL_ID = 2;
   static final int MENU_LOADLEVEL_CHOOSE_TEAM_ID = 3;
   TeamData[] tTeams = new TeamData[EAnimals._ANIMALS_COUNT]; // [mod] 12 -> toutes les equipes
   static SoccerMenuShowObjectModule m_cModuleShowFB = null;
   int m_nChosen = 0;
   int m_nChosenPlayer1 = 0;
   int m_nPlayer = 0;
   float m_fCommentDelay = 2.0F;
   UIStatic cTeamName = null;
   UIStatic cTeamInfo = null;
   UIWindow cTeamLogo = null;
   // [mod] barres des stats (Force, Précision, Vitesse) : elles partent de la gauche, la moyenne des équipes est au
   // milieu ; orange dans la moyenne, vert au-dessus, rouge en dessous ; effet en clair à droite :
   // mise en page mods/ui/make_choose_team_scr.py, texture mods/art/make_stat_bars.py
   static final String _TEX = "data/menu/stat_bars.png";
   static final float[] _TEX_GREEN = new float[]{2.0F, 18.0F, 62.0F, 30.0F};
   static final float[] _TEX_RED = new float[]{2.0F, 34.0F, 62.0F, 46.0F};
   static final float[] _TEX_ORANGE = new float[]{2.0F, 66.0F, 62.0F, 78.0F};
   static final float _BAR_X = 0.1F;
   static final float _BAR_W = 0.8F;
   // [mod] 3.0 : 4e barre, réflexe du gardien (ETeams._STAT_KEEPER)
   static final String[] _STAT_IDS = new String[]{"STRENGTH", "ACCURACY", "TURNING", "KEEPER"};
   static final String[] _STAT_KEYS = new String[]{"TeamStatStrength", "TeamStatAccuracy", "TeamStatSpeed", "TeamStatKeeper"};
   UIStatic[] m_tStatEffect = new UIStatic[4];
   UIWindow[] m_tStatFill = new UIWindow[4];
   UITexture[] m_tStatGreen = new UITexture[4];
   UITexture[] m_tStatRed = new UITexture[4];
   UITexture[] m_tStatOrange = new UITexture[4];
   boolean m_bStatsLogged = false;
   UIStatic m_cToWinText = null;

   void OnOK() {
      this.DisableCallMethod("CommentOnTeam");
      if (this.m_nPlayer == 0) {
         this.m_nChosenPlayer1 = this.m_nChosen;
      }

      int nLevel = CoreLogic.m_nNextLevel;
      // [mod] le switch d'origine (un cas par equipe, stade = index) remplace par GetHomeField
      int nAnimal = this.tTeams[this.m_nChosen].m_nAnimalType;
      if (this.m_nPlayer == 0) {
         CoreLogic.m_cTeamDataLeft = ETeams.GetTeamData(nAnimal);
         CoreLogic.m_nNextLevel = ETeams.GetHomeField(nAnimal);
      } else {
         CoreLogic.m_cTeamDataRight = ETeams.GetTeamData(nAnimal);
      }

      if (CoreLogic.IsExtraLevel(nLevel)) {
         CoreLogic.m_nNextLevel = nLevel;
      }

      MenuChooseTeamColors cMenu = (MenuChooseTeamColors)((SoccerMainMenuModule)this.GetModule()).GetUI(3);
      if (this.m_nPlayer == 0) {
         cMenu.SetInfo(CoreLogic.m_cTeamDataLeft, this.m_nPlayer);
      } else {
         cMenu.SetInfo(CoreLogic.m_cTeamDataRight, this.m_nPlayer);
      }

      ((SoccerMainMenuModule)this.GetModule()).ShowUI(3);
   }

   void OnBack() {
      Commentator comm = this.GetCommentator();
      comm.StopTalking();
      this.DisableCallMethod("CommentOnTeam");
      if (ModLobby.IsMenu() && ModOnlineLeague.m_bPickTeam) {
         ModOnlineLeague.m_bPickTeam = false;
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_ONLINE_LEAGUE); // [mod] ligue en ligne
      } else if (ModLobby.IsMenu() && ModOnlineCup.m_bPickTeam) {
         ModOnlineCup.m_bPickTeam = false;
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_ONLINE_CUP); // [mod] tournoi en ligne
      } else if (ModLobby.IsMenu()) {
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_ONLINE); // [mod] en ligne : retour au salon
      } else if (this.m_nPlayer != 0) {
         this.m_nPlayer = 0;
         MenuBackground.SetPlayerType(0);
         this.m_nChosen = this.m_nChosenPlayer1;
         MenuChooseTeamColors cMenu = (MenuChooseTeamColors)((SoccerMainMenuModule)this.GetModule()).GetUI(3);
         cMenu.SetInfo(CoreLogic.m_cTeamDataLeft, 0);
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(3);
      } else if (CoreLogic.IsExtraLevel(CoreLogic.m_nNextLevel)) {
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(15);
      } else {
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(0);
      }
   }

   void CommentOnTeam() {
      int nChosenAnimal = this.tTeams[this.m_nChosen].m_nAnimalType;
      Commentator comm = this.GetCommentator();
      comm.StopTalking();
      comm.CommentWhileChoosingTeam(nChosenAnimal);
   }

   MenuChooseTeam() {
      super.m_sFiles = new String[]{"data\\menu\\scr\\ChooseTeam640.scr", "data\\menu\\scr\\ChooseTeam.scr", "data\\menu\\scr\\ChooseTeam1024.scr"};
   }

   void OnUICommand(UIWindow cSender, int nCommand) {
      super.OnUICommand(cSender, nCommand);
      if (nCommand == 1) {
         GameObject.LogLine("-i-- Double Click -----" + cSender.m_sId);
      }

      if (nCommand == 0) {
         int nID = -1;
         if (cSender.m_sId.equals("ID_BACK")) {
            nID = 100;
         }

         if (cSender.m_sId.equals("ID_OK")) {
            nID = 101;
         }

         if (cSender.m_sId.equals("ID_PREV")) {
            nID = 103;
         }

         if (cSender.m_sId.equals("ID_NEXT")) {
            nID = 102;
         }

         if (this.GetModule() != null) {
            switch (nID) {
               case 100:
                  this.OnBack();
                  break;
               case 101:
                  this.OnOK();
                  break;
               case 102:
                  this.OnNext();
                  break;
               case 103:
                  this.OnPrev();
                  break;
               default:
                  ((SoccerMenuModule)this.GetModule()).HandleUIClick(nID);
            }
         }

         GameObject.LogLine("-i--  Click -----" + cSender.m_sId);
      }

      if (nCommand == 5) {
         GameObject.LogLine("-i--  Sel -----" + cSender.m_sId + " z menu " + ((UIMenuButton)cSender).GetMenu().m_sId);
      }

      if (nCommand == 6) {
         GameObject.LogLine("-i--  Sel_dbClick -----" + cSender.m_sId + " z menu " + ((UIMenuButton)cSender).GetMenu().m_sId);
      }
   }

   void Info(String sText) {
      this.DisplayText(sText);
   }

   void RefreshAvailableTeams() {
      for (int i = 0; i < this.tTeams.length; i++) {
         m_cModuleShowFB.ReloadAnimalMesh(this.tTeams[i].m_nAnimalType);
      }
   }

   void Reset() {
      this.m_nPlayer = 0;
      this.m_nChosen = 0;
      this.m_nChosenPlayer1 = 0;
      m_cModuleShowFB.ResetScene();
   }

   public void OnInit() {
      super.OnInit();
      if (m_cModuleShowFB != null) {
         m_cModuleShowFB.InitModule();
      }

      UIStatic info = (UIStatic)this.GetElem("ID_INFO_FRAME");
      if (info != null) {
         info.SetTextPosFlags(ESpriteText.HORIZ_MIDDLE | ESpriteText.VERT_TOP);
      }

      this.cTeamName = (UIStatic)this.GetElem("ID_TEAM_NAME");
      this.cTeamInfo = (UIStatic)this.GetElem("ID_TEAM_INFO");
      this.cTeamLogo = this.GetElem("ID_LOGO_TEAM");

      for (int i = 0; i < this.tTeams.length; i++) {
         if (this.tTeams[i] != null) {
            this.tTeams[i].m_cLogo.m_cWindow = this.cTeamLogo;
            this.tTeams[i].m_cLogo.m_nId = this.cTeamLogo.AddTexture(this.tTeams[i].m_cLogo.m_sFileName);
         }
      }

      for (int i = 0; i < _STAT_IDS.length; i++) {
         this.m_tStatEffect[i] = (UIStatic)this.GetElem("ID_EFFECT_" + _STAT_IDS[i]);
         this.m_tStatFill[i] = this.GetElem("ID_FILL_" + _STAT_IDS[i]);
         if (this.m_tStatFill[i] != null) {
            this.m_tStatGreen[i] = MakeTexture(this.m_tStatFill[i], _TEX_GREEN);
            this.m_tStatRed[i] = MakeTexture(this.m_tStatFill[i], _TEX_RED);
            this.m_tStatOrange[i] = MakeTexture(this.m_tStatFill[i], _TEX_ORANGE);
         }
      }
      this.m_cToWinText = (UIStatic)this.GetElem("ID_MENU_CHOOSE");
   }

   public void Hide() {
      super.Hide();
      if (m_cModuleShowFB != null) {
         m_cModuleShowFB.Deactivate();
      }
   }

   void NextPlayer() {
      this.m_nChosen = 0;
      if (this.m_nChosen == this.m_nChosenPlayer1) {
         this.OnNext();
      }

      if (this.m_nPlayer != 0) {
         Tools.CrashLogWarning("MenuChooseTeam: niedozwolona proba zmiany gracza na nastepnego");
      } else {
         if (CoreLogic.m_bMultiplayer) {
            this.m_nPlayer = 1;
         } else {
            this.m_nPlayer = 2;
         }

         MenuBackground.SetPlayerType(this.m_nPlayer);
      }
   }

   void ShowInfo(int nTeam) {
      Commentator comm = this.GetCommentator();
      comm.StopTalking();
      this.DisableCallMethod("CommentOnTeam");
      if (this.tTeams[nTeam].IsAvailable()) {
         this.CallMethodIn("CommentOnTeam", this.m_fCommentDelay);
      }

      this.cTeamName.SetText(this.tTeams[nTeam].m_sName.toLowerCase());
      if (this.cTeamInfo.GetSize().Len() == 0.0F) {
         this.cTeamInfo.SetFont(this.cTeamInfo.m_sFontId);
         this.cTeamInfo.OnSizeAndPos();
      }

      String sText = null;
      sText = this.tTeams[nTeam].m_sInfo;
      this.cTeamInfo.SetText(sText);
      for (int i = 0; i < _STAT_IDS.length; i++) {
         this.ShowStat(i, this.tTeams[nTeam].m_nAnimalType);
      }

      this.LogStats();
      if (m_cModuleShowFB != null) {
         m_cModuleShowFB.SetFootballer(this.tTeams[nTeam].m_nAnimalType, this.tTeams[nTeam].m_nAnimalClothes);
      }

      this.cTeamLogo.SetTexture(this.tTeams[nTeam].m_cLogo);
      if (this.tTeams[nTeam].IsAvailable() && (this.m_nPlayer == 0 || nTeam != this.m_nChosenPlayer1)) {
         ((UIButton)this.GetElem("ID_OK")).SetDisabled(false);
      } else {
         ((UIButton)this.GetElem("ID_OK")).SetDisabled(true);
      }

      if (!this.tTeams[nTeam].IsAvailable()) {
         this.m_cToWinText.SetText("&&MenuChooseTeamToWin&&");
      } else {
         this.m_cToWinText.SetText("");
      }
   }

   static UITexture MakeTexture(UIWindow cWnd, float[] r) {
      UITexture cTex = new UITexture(_TEX, 64.0F, 128.0F, r[0], r[1], r[2], r[3]);
      cTex.m_cWindow = cWnd;
      cTex.m_nId = cWnd.AddTexture(_TEX);
      return cTex;
   }

   // [mod] une stat : barre remplie depuis la gauche ; la moyenne des équipes tombe au milieu (repère), l'équipe la plus
   // éloignée de la moyenne va jusqu'à un bout. Orange si l'effet en match arrondi est dans la moyenne (1 % ou moins),
   // sinon vert au-dessus et rouge en dessous ; texte = effet en match en %
   void ShowStat(int nStat, int nAnimal) {
      UIWindow cFill = this.m_tStatFill[nStat];
      UIStatic cText = this.m_tStatEffect[nStat];
      if (cFill == null || cText == null) {
         return;
      }

      float fDev = ETeams.GetStatValue(nStat, nAnimal) - ETeams.GetStatAverage(nStat);
      float fRatio = 0.5F + 0.5F * fDev / ETeams.GetStatMaxSpread(nStat);
      float fWidth = _BAR_W * Math.max(0.03F, Math.min(1.0F, fRatio));
      int nPct = ETeams.GetStatEffectPct(nStat, nAnimal);
      Vector vPos = cFill.GetLogicPos();
      cFill.SetLogicPos(new Vector(_BAR_X, vPos.fY, 0.0F));
      cFill.SetLogicSize(new Vector(fWidth, cFill.GetLogicSize().fY, 0.0F));
      cFill.SetTextureAlpha(1.0F);
      if (Math.abs(nPct) <= 1) {
         cFill.SetTexture(this.m_tStatOrange[nStat]);
         cText.SetText(Text.Get("&TeamStatAverage&"));
         cText.SetTextColor(1.0F, 0.75F, 0.35F);
      } else {
         cFill.SetTexture(nPct > 0 ? this.m_tStatGreen[nStat] : this.m_tStatRed[nStat]);
         String sKey = _STAT_KEYS[nStat] + (nPct > 0 ? "Up" : "Down");
         cText.SetText(Replace(Text.Get("&" + sKey + "&"), "#", String.valueOf(Math.abs(nPct))));
         if (nPct > 0) {
            cText.SetTextColor(0.55F, 1.0F, 0.5F);
         } else {
            cText.SetTextColor(1.0F, 0.55F, 0.45F);
         }
      }
   }

   static String Replace(String s, String sOld, String sNew) {
      int i = s.indexOf(sOld);
      return i < 0 ? s : s.substring(0, i) + sNew + s.substring(i + sOld.length());
   }

   // [mod] une fois par lancement, les effets de toutes les équipes dans crash.log (contrôle de l'écran)
   void LogStats() {
      if (this.m_bStatsLogged) {
         return;
      }

      this.m_bStatsLogged = true;
      String sLine = "[mod] stats menu (moyennes " + ETeams.GetStatAverage(0) + " / " + ETeams.GetStatAverage(1) + " / "
         + ETeams.GetStatAverage(2) + " / " + ETeams.GetStatAverage(3) + ")\n";

      for (int a = 0; a < EAnimals._ANIMALS_COUNT; a++) {
         sLine = sLine + "  " + EAnimals.m_sNames[a] + " : force " + ETeams.GetStatEffectPct(0, a) + " %, precision "
            + ETeams.GetStatEffectPct(1, a) + " %, vitesse " + ETeams.GetStatEffectPct(2, a) + " %, gardien "
            + ETeams.GetStatEffectPct(3, a) + " % (retard x" + ETeams.GetKeeperNoticeMul(a) + ")\n";
      }

      GameObject.CrashLog(sLine);
   }

   public void Show() {
      this.DisableCallMethod("CommentOnTeam");
      this.RefreshAvailableTeams();
      this.GetCommentator().StopTalking();
      if (this.m_nPlayer == 0) {
         this.AddToSlideIn((UIButton)this.GetElem("ID_BACK"));
         this.AddToSlideIn((UIButton)this.GetElem("ID_OK"));
      } else {
         this.RemoveFromSlideIn((UIButton)this.GetElem("ID_BACK"));
         this.RemoveFromSlideIn((UIButton)this.GetElem("ID_OK"));
      }

      this.ShowInfo(this.m_nChosen);
      if (m_cModuleShowFB != null) {
         m_cModuleShowFB.Activate();
      }

      super.m_sTitle = Text.Get("&MenuTitleChooseTeam&");
      super.Show();
   }

   public void OnCreate() {
      super.OnCreate();
      this.tTeams[0] = ETeams.GetTeamData(Championships.m_nAvailableTeams[0]);
      this.tTeams[1] = ETeams.GetTeamData(Championships.m_nAvailableTeams[1]);
      this.tTeams[2] = ETeams.GetTeamData(Championships.m_nAvailableTeams[2]);
      this.tTeams[3] = ETeams.GetTeamData(Championships.m_nAvailableTeams[3]);
      this.tTeams[4] = ETeams.GetTeamData(Championships.m_nAvailableTeams[4]);
      this.tTeams[5] = ETeams.GetTeamData(Championships.m_nAvailableTeams[5]);
      this.tTeams[6] = ETeams.GetTeamData(Championships.m_nFinalOpponents[0]);
      this.tTeams[7] = ETeams.GetTeamData(Championships.m_nFinalOpponents[1]);
      this.tTeams[8] = ETeams.GetTeamData(Championships.m_nFinalOpponents[2]);
      this.tTeams[9] = ETeams.GetTeamData(Championships.m_nFinalOpponents[3]);
      this.tTeams[10] = ETeams.GetTeamData(Championships.m_nFinalOpponents[4]);
      this.tTeams[11] = ETeams.GetTeamData(Championships.m_nFinalOpponents[5]);
      // [mod] nouvelles equipes, en fin de carrousel
      this.tTeams[12] = ETeams.GetTeamData(EAnimals._ANIMAL_PANDA);
      this.tTeams[13] = ETeams.GetTeamData(EAnimals._ANIMAL_TIGER);
      this.tTeams[14] = ETeams.GetTeamData(EAnimals._ANIMAL_PENGUIN);
      this.tTeams[15] = ETeams.GetTeamData(EAnimals._ANIMAL_ELEPHANT);
      if (!SoccerGame.m_bMenuEditor) {
         m_cModuleShowFB = (SoccerMenuShowObjectModule)this.CreateObject("SoccerMenuShowObjectModule");
      }
   }

   // [mod] test sans souris : ChooseTeamTest(animal) dans debugconf.scr ouvre cet écran sur cette équipe (MenuMain), une fois
   private static int m_nDebugTest = -2;

   static int GetDebugTest() {
      if (m_nDebugTest == -2) {
         m_nDebugTest = -1;

         for (ParseKeyword key = GameObject.ParseFile("debugconf.scr"); key != null; key = key.GetNext()) {
            if (key.Equals("ChooseTeamTest")) {
               m_nDebugTest = key.GetIParam(0);
            }
         }

         return m_nDebugTest;
      }

      return -1;
   }

   // place dans le carrousel de l'équipe de cet animal (0 si absente)
   void ChooseAnimal(int nAnimal) {
      for (int i = 0; i < this.tTeams.length; i++) {
         if (this.tTeams[i] != null && this.tTeams[i].m_nAnimalType == nAnimal) {
            this.m_nChosen = i;
         }
      }
   }

   void OnPrev() {
      this.m_nChosen += -1;
      if (this.m_nChosen < 0) {
         this.m_nChosen = this.tTeams.length - 1;
      }

      if (this.tTeams[this.m_nChosen] == null) {
         this.OnPrev();
      } else {
         this.ShowInfo(this.m_nChosen);
      }
   }

   TeamData[] GetTeams() {
      return this.tTeams;
   }

   void OnNext() {
      this.m_nChosen++;
      this.m_nChosen = this.m_nChosen % this.tTeams.length;
      if (this.tTeams[this.m_nChosen] == null) {
         this.OnNext();
      } else {
         this.ShowInfo(this.m_nChosen);
      }
   }
}
