// [mod] Mini patch note du menu principal (MenuMain, ID_PATCH_TITLE et ID_PATCH dans Main*.scr).
// Texte dans data\lang\<code>\patchnote.scr, au format de texts.scr (fr/en en cp1252, pl en cp1250, CRLF) :
// String("PatchTitle", ...) puis String("PatchLine1", ...) .. PatchLine8, une nouveauté par ligne.
// À réécrire dans les trois langues à chaque nouvelle version (voir notes/i18n.md).
// Le fichier passe par Text.FromFile, comme texts.scr : GameObject.ParseFile rend les accents sous une autre forme,
// que SetText n'affiche pas bien (« Nouveaut,s »).
class ModPatchNote {
   static final int _MAX_LINES = 8;
   // tailles en pixels des polices du titre (FLRoman16/21/28) et des lignes (FLRomanSmall) par résolution 640/800/1024
   // (SoccerFonts) : elles ne grandissent pas avec l'image (fenêtre moderne en HD), d'où le calcul du cadre en pixels
   static final int[] _TITLE_PX = new int[]{16, 21, 28};
   static final int[] _LINE_PX = new int[]{16, 16, 21};
   static final float _BOTTOM = 0.92F; // bas du cadre, en fraction de la hauteur de l'écran
   static final float _PAD = 0.018F; // marge intérieure du cadre
   static boolean m_bLoaded = false;
   static String m_sTitle = "";
   static String m_sLines = "";
   static int m_nLines = 0;
   static int m_nMaxChars = 0; // lettres de la ligne la plus longue

   // MenuMain.OnInit : remplit le titre et les lignes, et ajuste la hauteur du cadre (ancré en bas) au texte.
   // Sans fichier ni ligne, tout est caché.
   static void Layout(UIWindow cPanel, UIStatic cTitle, UIStatic cLines) {
      if (cPanel == null || cTitle == null || cLines == null) {
         return;
      }

      Load();
      if (m_nLines == 0 && m_sTitle.length() == 0) {
         cPanel.SetVisible(false);
         cTitle.SetVisible(false);
         cLines.SetVisible(false);
         return;
      }

      cTitle.SetText(m_sTitle);
      cLines.SetText(m_sLines);
      int nRes = Math.max(0, Math.min(2, SoccerGame.GetResolution()));
      float fH = (float)GameObject.GetScreenHeight();
      if (fH <= 0.0F) {
         return; // on garde les positions de Main*.scr
      }

      float fTitle = _TITLE_PX[nRes] * 1.15F / fH;
      float fGap = _TITLE_PX[nRes] * 0.35F / fH;
      float fLines = (m_nLines * _LINE_PX[nRes] * 1.1F + 6.0F) / fH;
      float fPanel = fTitle + fGap + fLines + 2.0F * _PAD;
      float fTop = _BOTTOM - fPanel;
      // largeur : ligne la plus longue (environ 0,5 px par pixel de police et par lettre), dans la zone 4:3 de
      // l'interface (largeur = hauteur * 4/3) ; au plus la largeur de Main*.scr, cadre ancré à droite
      float fW = fH * 4.0F / 3.0F;
      float fText = Math.max(m_nMaxChars * _LINE_PX[nRes] * 0.5F, m_sTitle.length() * _TITLE_PX[nRes] * 0.55F) / fW;
      float fMaxPanel = cPanel.GetLogicSize().fX;
      float fPadX = cTitle.GetLogicPos().fX - cPanel.GetLogicPos().fX;
      float fPanelW = Math.min(fMaxPanel, fText + 2.0F * fPadX);
      float fRight = cPanel.GetLogicPos().fX + fMaxPanel;
      float fLeft = fRight - fPanelW;
      cPanel.SetLogicPos(new Vector(fLeft, fTop, 0.0F));
      cPanel.SetLogicSize(new Vector(fPanelW, fPanel, 0.0F));
      cTitle.SetLogicPos(new Vector(fLeft + fPadX, fTop + _PAD, 0.0F));
      cTitle.SetLogicSize(new Vector(fPanelW - fPadX, fTitle, 0.0F));
      cLines.SetLogicPos(new Vector(fLeft + fPadX, fTop + _PAD + fTitle + fGap, 0.0F));
      cLines.SetLogicSize(new Vector(fPanelW - fPadX, fLines, 0.0F));
   }

   static void Load() {
      if (m_bLoaded) {
         return;
      }

      m_bLoaded = true;
      String sFile = "data\\lang\\" + ModLang._CODES[ModLang.m_nLang] + "\\patchnote.scr";
      if (!new java.io.File(sFile).exists()) {
         return;
      }

      String sCheck = Text.Get("&GameName&");
      if (!Text.FromFile(sFile)) {
         GameObject.CrashLog("ModPatchNote : fichier illisible " + sFile + "\n");
      }

      m_sTitle = Get("PatchTitle");
      StringBuffer sb = new StringBuffer();

      for (int i = 1; i <= _MAX_LINES; i++) {
         String s = Get("PatchLine" + i);
         if (s.length() == 0) {
            continue;
         }

         if (sb.length() > 0) {
            sb.append("\n");
         }

         sb.append(s);
         m_nLines++;
         m_nMaxChars = Math.max(m_nMaxChars, s.length());
      }

      m_sLines = sb.toString();
      // si Text.FromFile a remplacé les textes du jeu au lieu de les compléter, on recharge texts.scr
      if (!sCheck.equals(Text.Get("&GameName&"))) {
         GameObject.CrashLog("ModPatchNote : textes du jeu recharges\n");
         Text.FromFile(ModLang.TextsFile());
      }
   }

   // texte d'une clé, ou "" si elle manque (Text.Get rend alors la clé elle-même)
   static String Get(String sKey) {
      String s = Text.Get("&" + sKey + "&");
      return s == null || s.indexOf(sKey) >= 0 ? "" : s;
   }

   static String GetTitle() {
      Load();
      return m_sTitle;
   }

   static String GetLines() {
      Load();
      return m_sLines;
   }
}
