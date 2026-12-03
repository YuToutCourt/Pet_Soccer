import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.io.FileWriter;

// [mod] Langue du jeu (voir notes/i18n.md) : fr, en ou pl, gardée dans lang.dat (une ligne, le code).
// Chaque langue a ses textes (data\lang\<code>\texts.scr) et ses polices (Data\Panel\<dossier>\) : les polices
// françaises n'ont que les accents français (cp1252), celles de l'édition polonaise que les lettres polonaises (cp1250).
// Le choix de l'écran Options ne prend effet qu'au prochain lancement : les textes et les menus sont chargés au début.
class ModLang {
   static final String _SAVE_FILE = "lang.dat";
   static final String[] _CODES = new String[]{"fr", "en", "pl"};
   // dossier des polices de chaque langue, dans Data\Panel (l'anglais n'a que des lettres sans accent)
   static final String[] _FONT_DIRS = new String[]{"fr", "fr", "pl"};
   static final int _FR = 0;
   static final int _EN = 1;
   static final int _PL = 2;
   // langue chargée au lancement, et langue choisie pour le prochain lancement
   static int m_nLang = _FR;
   static int m_nNextLang = _FR;

   // appelé par SoccerGame.OnPreInitialize, avant le chargement des textes
   static void Load() {
      m_nLang = _FR;
      File f = new File(_SAVE_FILE);
      if (f.exists()) {
         try {
            BufferedReader in = new BufferedReader(new FileReader(f));
            String sLine = in.readLine();
            in.close();
            int n = Find(sLine != null ? sLine.trim() : "");
            if (n >= 0) {
               m_nLang = n;
            }
         } catch (Exception e) {
            GameObject.CrashLog("ModLang.Load " + e + "\n");
         }
      }

      m_nNextLang = m_nLang;
   }

   static void SetNext(int nLang) {
      m_nNextLang = nLang;
      try {
         FileWriter out = new FileWriter(_SAVE_FILE);
         out.write(_CODES[nLang] + "\r\n");
         out.close();
      } catch (Exception e) {
         GameObject.CrashLog("ModLang.SetNext " + e + "\n");
      }
   }

   static int Find(String sCode) {
      for (int i = 0; i < _CODES.length; i++) {
         if (_CODES[i].equals(sCode)) {
            return i;
         }
      }

      return -1;
   }

   static String TextsFile() {
      return "data\\lang\\" + _CODES[m_nLang] + "\\texts.scr";
   }

   // nom passé à LoadFont : le moteur lit Data/Panel/<nom><taille>.dat
   static String Font(String sTTFName) {
      return _FONT_DIRS[m_nLang] + "/" + sTTFName;
   }

   // image traduite : « dossier/<code>/fichier » si elle existe (ex. badges de rang, logos/en/T_Rank_Or.png), sinon
   // l'image d'origine (en français)
   static String Asset(String sPath) {
      if (m_nLang == _FR || sPath == null) {
         return sPath;
      }

      int n = Math.max(sPath.lastIndexOf('/'), sPath.lastIndexOf('\\'));
      String sLocal = sPath.substring(0, n + 1) + _CODES[m_nLang] + "/" + sPath.substring(n + 1);
      return new File(sLocal).exists() ? sLocal : sPath;
   }

   // pluriel : sKey pour un, sKey + "N" pour plusieurs, et en polonais sKey + "Few" pour 2-4, 22-24... (pas 12-14)
   // ex. Plural(3, "SurvivalWave") -> texte de SurvivalWaveN (fr, en) ou SurvivalWaveFew (pl)
   static String Plural(int n, String sKey) {
      return Text.Get("&" + sKey + PluralSuffix(n) + "&");
   }

   static String PluralSuffix(int n) {
      int a = n < 0 ? -n : n;
      switch (m_nLang) {
         case _FR:
            return a <= 1 ? "" : "N";
         case _PL:
            if (a == 1) {
               return "";
            }

            return a % 10 >= 2 && a % 10 <= 4 && (a % 100 < 12 || a % 100 > 14) ? "Few" : "N";
         default:
            return a == 1 ? "" : "N";
      }
   }
}
