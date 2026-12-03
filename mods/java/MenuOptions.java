public class MenuOptions extends SoccerUserInterface {
   static final String MENU_OPTIONS_AUDIO_VIDEO = "ID_AUDIO_VIDEO";
   static final String MENU_OPTIONS_MATCH = "ID_MATCH";
   static final String MENU_OPTIONS_CONTROLS = "ID_CONTROLS";
   static final String MENU_OPIONS_BACK = "ID_BACK";
   static final int MENU_OPTIONS_AUDIO_VIDEO_ID = 300;
   static final int MENU_OPTIONS_MATCH_ID = 301;
   static final int MENU_OPTIONS_CONTROLS_ID = 302;
   static final int MENU_OPIONS_BACK_ID = 303;
   UIMenu m_cMenu = null;

   void OnAudioVideo() {
      ((SoccerMainMenuModule)this.GetModule()).ShowUI(6);
   }

   void OnBack() {
      ((SoccerMainMenuModule)this.GetModule()).ShowUI(0);
   }

   MenuOptions() {
      super.m_sFiles = new String[]{"data\\menu\\scr\\Options640.scr", "data\\menu\\scr\\Options.scr", "data\\menu\\scr\\Options1024.scr"};
   }

   void OnUICommand(UIWindow cSender, int nCommand) {
      super.OnUICommand(cSender, nCommand);
      if (nCommand == 1) {
         GameObject.LogLine("-i-- Double Click -----" + cSender.m_sId);
      }

      // [mod] écran Mods, déplacé ici depuis le menu principal
      if (nCommand == 0 && "ID_MODS".equals(cSender.m_sId)) {
         ((SoccerMainMenuModule)this.GetModule()).ShowUI(SoccerMainMenuModule._UI_MODS);
         return;
      }

      // [mod] multijoueur local : le bouton « multijoueur » du menu principal mène en ligne
      if (nCommand == 0 && "ID_LOCAL".equals(cSender.m_sId)) {
         this.OnLocal();
         return;
      }

      // [mod] langue du jeu
      if (nCommand == 0 && "ID_LANG".equals(cSender.m_sId)) {
         this.OnLang();
         return;
      }

      if (nCommand == 0) {
         int nID = this.TranslateIdToInt(cSender.m_sId);
         switch (nID) {
            case 300:
               this.OnAudioVideo();
               break;
            case 301:
               this.OnMatch();
               break;
            case 302:
               this.OnControls();
               break;
            case 303:
               this.OnBack();
               break;
            default:
               ((SoccerMenuModule)this.GetModule()).HandleUIClick(nID);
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

   int TranslateIdToInt(String sId) {
      int nID = -1;
      if (sId.equals("ID_AUDIO_VIDEO")) {
         nID = 300;
      }

      if (sId.equals("ID_MATCH")) {
         nID = 301;
      }

      if (sId.equals("ID_CONTROLS")) {
         nID = 302;
      }

      if (sId.equals("ID_BACK")) {
         nID = 303;
      }

      return nID;
   }

   void OnUINotify(UIWindow cSender, int nEvent) {
      if (cSender instanceof UIMenuButtonFlying) {
         int nID = this.TranslateIdToInt(cSender.m_sId);
         if (nID != -1) {
            if (nEvent == 0 && nID != 303) {
               ((SoccerMainMenuModule)this.GetModule()).SetOptionsObjectsFocus(nID);
            } else {
               ((SoccerMainMenuModule)this.GetModule()).SetOptionsObjectsFocus(-1);
            }
         }
      }
   }

   // [mod] l'ancien MenuMain.OnMultiplayer : écran 16 (MenuMultiplayer), deux joueurs sur ce PC
   void OnLocal() {
      CoreLogic.m_bMultiplayer = true;
      MenuBackground.SetPlayerType(-1);
      ((SoccerMainMenuModule)this.GetModule()).GetUI(16).Reset();
      ((SoccerMainMenuModule)this.GetModule()).ShowUI(16);
   }

   void OnMatch() {
      ((SoccerMainMenuModule)this.GetModule()).ShowUI(8);
   }

   public void OnInit() {
      super.OnInit();
      this.AddToSlideIn((UIButton)this.GetElem("ID_AUDIO_VIDEO"), 0.0F);
      this.AddToSlideIn((UIButton)this.GetElem("ID_CONTROLS"), 0.075F);
      this.AddToSlideIn((UIButton)this.GetElem("ID_MATCH"), 0.15F);
      this.AddToSlideIn((UIButton)this.GetElem("ID_MODS"), 0.22500001F); // [mod]
      this.AddToSlideIn((UIButton)this.GetElem("ID_LOCAL"), 0.3F); // [mod]
      this.AddToSlideIn((UIButton)this.GetElem("ID_LANG"), 0.375F); // [mod]
      this.AddToSlideIn((UIButton)this.GetElem("ID_BACK"), 0.45F);
      this.ShowLang();
   }

   // [mod] « langue : FR » : la langue du prochain lancement (ModLang)
   static final int DLG_LANG = 40;

   void ShowLang() {
      UIButton b = (UIButton)this.GetElem("ID_LANG");
      if (b != null) {
         b.SetText(Text.Get("&MenuOptionsLang&") + " : " + ModLang._CODES[ModLang.m_nNextLang].toUpperCase());
      }
   }

   void OnLang() {
      ModLang.SetNext((ModLang.m_nNextLang + 1) % ModLang._CODES.length);
      this.ShowLang();
      if (ModLang.m_nNextLang != ModLang.m_nLang) {
         String sName = Text.Get("&LangName" + ModLang.m_nNextLang + "&");
         this.YesNoDialog(DLG_LANG, Text.Get("&LangTitle&"), Text.Get("&LangRestart1&") + sName + Text.Get("&LangRestart2&"), null, null);
      }
   }

   void OnYesFromDlg(int nID) {
      super.OnYesFromDlg(nID);
      if (nID == DLG_LANG) {
         SoccerGame.SaveAttrib();
         GameObject.ExitGame();
      }
   }

   void OnControls() {
      ((SoccerMainMenuModule)this.GetModule()).ShowUI(7);
   }

   public void OnCreate() {
      super.OnCreate();
      super.m_sTitle = Text.Get("&MenuTitleOptions&");
   }
}
