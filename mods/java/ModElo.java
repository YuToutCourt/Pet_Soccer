import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.io.FileWriter;
import java.util.Enumeration;
import java.util.Hashtable;
import java.util.StringTokenizer;

// [mod] Classement Elo par profil, réglages dans data\elo.scr, sauvegarde dans elo.dat (voir notes/elo.md)
class ModElo {
   static final String _CONFIG_FILE = "data\\elo.scr";
   static final String _SAVE_FILE = "elo.dat";
   static final int _MAX_RANKS = 16;
   static final int _MAX_DIVS = 5;
   // elo.dat : ligne "version;2" = Elo déjà converti à la nouvelle échelle (départ 400, IA 0..1800)
   static final int _SAVE_VERSION = 2;
   // ancienne échelle (IA 600..2000) -> nouvelle (IA 0..1800), niveau par niveau, pour convertir un vieux elo.dat
   private static final int[] _OLD_AI = new int[]{600, 750, 900, 1050, 1200, 1350, 1500, 1650, 1800, 2000};
   private static final int[] _NEW_AI = new int[]{0, 200, 400, 600, 800, 1000, 1200, 1400, 1600, 1800};
   // champs d'un profil dans m_tRecords
   static final int _ELO = 0;
   static final int _GAMES = 1;
   static final int _WINS = 2;
   static final int _DRAWS = 3;
   static final int _LOSSES = 4;
   static final int _PEAK = 5;
   static final int _FIELDS = 6;
   private static boolean m_bLoaded = false;
   private static int m_nStart = 400;
   private static float m_fK = 32.0F;
   private static int m_nPlacementGames = 10;
   private static float m_fPlacementK = 48.0F;
   private static boolean m_bAbandonIsLoss = true;
   private static int[] m_nAIElo = new int[]{0, 0, 200, 400, 600, 800, 1000, 1200, 1400, 1600, 1800};
   private static int m_nRankedOffset = 0;
   private static int m_nRanks = 0;
   private static int[] m_nRankMin = new int[_MAX_RANKS];
   private static float[][] m_fRankColor = new float[_MAX_RANKS][3];
   private static int m_nDivisions = 1; // divisions par rang (le dernier rang n'en a pas)
   // badge de chaque palier (GetStep), et badge du rang entier (division 0 dans elo.scr)
   private static String[] m_sStepBadge = new String[_MAX_RANKS * _MAX_DIVS];
   private static String[] m_sRankBadge = new String[_MAX_RANKS];
   private static Hashtable m_tRecords = new Hashtable();
   // résultat du dernier match, affiché sur l'écran de fin de match
   static boolean m_bLastRated = false;
   static int m_nLastDelta = 0;
   static int m_nLastOldElo = 0;
   static int m_nLastOldRank = 0;
   static int m_nLastOldStep = 0;
   static boolean m_bLastAbandonRated = false; // l'abandon a compté (lu par ModStats)
   static boolean m_bLastCheat = false; // match non classé à cause d'une triche (menu Mods)

   static void Load() {
      if (m_bLoaded) {
         return;
      }

      m_bLoaded = true;
      ParseKeyword root = GameObject.ParseFile(_CONFIG_FILE);
      if (root == null) {
         GameObject.CrashLog("[mod] " + _CONFIG_FILE + " absent, reglages Elo par defaut\n");
      }

      for (ParseKeyword key = root; key != null; key = key.GetNext()) {
         if (key.Equals("Start")) {
            m_nStart = key.GetIParam(0);
         }

         if (key.Equals("K")) {
            m_fK = key.GetFParam(0);
         }

         if (key.Equals("Placement")) {
            m_nPlacementGames = key.GetIParam(0);
            m_fPlacementK = key.GetFParam(1);
         }

         if (key.Equals("AbandonIsLoss")) {
            m_bAbandonIsLoss = key.GetIParam(0) == 1;
         }

         if (key.Equals("RankedOffset")) {
            m_nRankedOffset = key.GetIParam(0);
         }

         if (key.Equals("AIElo")) {
            int nLevel = key.GetIParam(0);
            if (nLevel >= 1 && nLevel < m_nAIElo.length) {
               m_nAIElo[nLevel] = key.GetIParam(1);
            }
         }

         if (key.Equals("Rank") && m_nRanks < _MAX_RANKS) {
            m_nRankMin[m_nRanks] = key.GetIParam(0);
            m_fRankColor[m_nRanks][0] = key.GetFParam(1);
            m_fRankColor[m_nRanks][1] = key.GetFParam(2);
            m_fRankColor[m_nRanks][2] = key.GetFParam(3);
            m_nRanks++;
         }

         if (key.Equals("Divisions")) {
            m_nDivisions = Math.max(1, Math.min(_MAX_DIVS, key.GetIParam(0)));
         }

         if (key.Equals("RankBadge")) {
            int nRank = key.GetIParam(0);
            int nDiv = key.GetIParam(1);
            if (nRank >= 0 && nRank < _MAX_RANKS && nDiv == 0) {
               m_sRankBadge[nRank] = key.GetSParam(2);
            } else if (nRank >= 0 && nRank < _MAX_RANKS && nDiv > 0 && nDiv <= m_nDivisions) {
               // division 3 (la plus basse) = premier palier du rang ; Divisions doit être avant RankBadge
               m_sStepBadge[nRank * _MAX_DIVS + (m_nDivisions - nDiv)] = key.GetSParam(2);
            }
         }
      }

      if (m_nRanks == 0) {
         m_nRankMin[0] = 0;
         m_fRankColor[0][0] = m_fRankColor[0][1] = m_fRankColor[0][2] = 1.0F;
         m_nRanks = 1;
      }

      LoadRecords();
      GameObject.CrashLog("[mod] Elo charge : " + m_tRecords.size() + " profil(s), " + m_nRanks + " rangs\n");
   }

   // elo.dat : une ligne par profil, "nom;elo;matchs;victoires;nuls;defaites;record", et "version;2" en tête
   private static void LoadRecords() {
      File f = new File(_SAVE_FILE);
      if (!f.exists()) {
         return;
      }

      int nVersion = 1;

      try {
         BufferedReader in = new BufferedReader(new FileReader(f));

         for (String sLine = in.readLine(); sLine != null; sLine = in.readLine()) {
            StringTokenizer tok = new StringTokenizer(sLine, ";");
            if (tok.countTokens() == 2 && sLine.startsWith("version;")) {
               tok.nextToken();
               nVersion = Integer.parseInt(tok.nextToken().trim());
            } else if (tok.countTokens() == _FIELDS + 1) {
               String sName = tok.nextToken();
               int[] tRecord = new int[_FIELDS];

               for (int i = 0; i < _FIELDS; i++) {
                  tRecord[i] = Integer.parseInt(tok.nextToken().trim());
               }

               m_tRecords.put(sName, tRecord);
            }
         }

         in.close();
      } catch (Exception e) {
         GameObject.CrashLog("[mod] Elo : lecture de " + _SAVE_FILE + " impossible : " + e + "\n");
         return;
      }

      if (nVersion < _SAVE_VERSION) {
         ConvertOldScale();
      }
   }

   // ancienne échelle (départ 1000, IA 600..2000) -> nouvelle (départ 400, IA 0..1800) : même place par rapport à l'IA
   static int ConvertOldElo(int nOld) {
      int n = _OLD_AI.length;
      int nNew;
      if (nOld <= _OLD_AI[0]) {
         nNew = nOld - _OLD_AI[0] + _NEW_AI[0];
      } else if (nOld >= _OLD_AI[n - 1]) {
         nNew = nOld - _OLD_AI[n - 1] + _NEW_AI[n - 1];
      } else {
         int i = 1;
         while (nOld > _OLD_AI[i]) {
            i++;
         }

         float t = (float)(nOld - _OLD_AI[i - 1]) / (_OLD_AI[i] - _OLD_AI[i - 1]);
         nNew = Math.round(_NEW_AI[i - 1] + t * (_NEW_AI[i] - _NEW_AI[i - 1]));
      }

      return Math.max(0, nNew);
   }

   private static void ConvertOldScale() {
      Enumeration names = m_tRecords.keys();

      while (names.hasMoreElements()) {
         String sName = (String)names.nextElement();
         int[] tRecord = (int[])m_tRecords.get(sName);
         int nOld = tRecord[_ELO];
         tRecord[_ELO] = ConvertOldElo(tRecord[_ELO]);
         tRecord[_PEAK] = ConvertOldElo(tRecord[_PEAK]);
         GameObject.CrashLog("[mod] Elo " + sName + " : nouvelle echelle " + nOld + " -> " + tRecord[_ELO] + "\n");
      }

      SaveRecords();
   }

   private static void SaveRecords() {
      try {
         FileWriter out = new FileWriter(_SAVE_FILE);
         out.write("version;" + _SAVE_VERSION + "\r\n");
         Enumeration names = m_tRecords.keys();

         while (names.hasMoreElements()) {
            String sName = (String)names.nextElement();
            int[] tRecord = (int[])m_tRecords.get(sName);
            out.write(sName);

            for (int i = 0; i < _FIELDS; i++) {
               out.write(";" + tRecord[i]);
            }

            out.write("\r\n");
         }

         out.close();
      } catch (Exception e) {
         GameObject.CrashLog("[mod] Elo : ecriture de " + _SAVE_FILE + " impossible : " + e + "\n");
      }
   }

   private static String GetPlayerName() {
      PlayerSave player = CoreLogic.GetPlayer();
      if (player == null || player.m_Name == null) {
         return "default";
      }

      // ';' sert de séparateur dans elo.dat
      return player.m_Name.replace(';', ',');
   }

   private static int[] GetRecord() {
      Load();
      String sName = GetPlayerName();
      int[] tRecord = (int[])m_tRecords.get(sName);
      if (tRecord == null) {
         tRecord = new int[_FIELDS];
         tRecord[_ELO] = m_nStart;
         tRecord[_PEAK] = m_nStart;
         m_tRecords.put(sName, tRecord);
      }

      return tRecord;
   }

   // copie du bilan du profil courant (champs _ELO.._PEAK), pour ModSoloRank
   static int[] GetSoloRecord() {
      int[] tRecord = GetRecord();
      int[] tCopy = new int[_FIELDS];
      System.arraycopy(tRecord, 0, tCopy, 0, _FIELDS);
      return tCopy;
   }

   // seuls les matchs d'un humain contre l'IA comptent
   private static boolean IsHumanVsAI() {
      return !CoreLogic.m_bDemo && !CoreLogic.m_bMultiplayer && SoccerModule.m_cMatch != null;
   }

   // ... et sans triche de match (menu Mods)
   private static boolean IsRatedMatch() {
      // [mod] survie : non classée par défaut (Rated dans survival.scr)
      return IsHumanVsAI() && !ModOptions.IsMatchCheat() && (!ModSurvival.IsActive() || ModSurvival.IsRated());
   }

   // appelé par AIMatch.AfterMatch (fin normale ou but en or)
   static void OnMatchEnd(AIMatch cMatch) {
      m_bLastRated = false;
      m_bLastCheat = IsHumanVsAI() && ModOptions.IsMatchCheat();
      if (IsRatedMatch()) {
         // m_nScoreLeft = hôte. Les index d'équipe suivent les côtés du terrain : après la mi-temps
         // (hors but en or) l'hôte est l'équipe 1 (même règle que MenuInGame.ShowInfo).
         // En championnat le joueur peut être l'invité.
         int nHostTeam = cMatch.m_nHalfNo != 0 && !cMatch.m_bGoldGoal ? 1 : 0;
         boolean bPlayerHost = cMatch.GetTeam(nHostTeam).m_bUserControled;
         int nFor = bPlayerHost ? cMatch.m_nScoreLeft : cMatch.m_nScoreRight;
         int nAgainst = bPlayerHost ? cMatch.m_nScoreRight : cMatch.m_nScoreLeft;
         Rate(nFor, nAgainst, "match " + nFor + "-" + nAgainst);
         m_bLastRated = true;
      }
   }

   // appelé par MenuInGame quand on quitte ou recommence un match en cours
   static void OnAbandon() {
      Load();
      m_bLastAbandonRated = false;
      if (m_bAbandonIsLoss && IsRatedMatch()) {
         Rate(0, 1, "abandon");
         m_bLastAbandonRated = true;
      }
   }

   private static void Rate(int nFor, int nAgainst, String sWhat) {
      int[] tRecord = GetRecord();
      // [mod] Classé : niveau fractionnaire, l'IA a l'Elo interpolé (CoreLogic.GetDiffLevelF)
      float fLevel = Math.max(1.0F, Math.min(CoreLogic.GetDiffLevelF(), ModDifficulty.GetMaxLevelF()));
      int nAIElo = Math.round(GetAIEloF(fLevel));
      float fExpected = (float)(1.0 / (1.0 + Math.pow(10.0, (nAIElo - tRecord[_ELO]) / 400.0)));
      float fScore = nFor > nAgainst ? 1.0F : (nFor == nAgainst ? 0.5F : 0.0F);
      // écart de buts : x1 jusqu'à 1 but, x1.5 à 2 buts, puis (11 + écart) / 8
      int nMargin = Math.abs(nFor - nAgainst);
      float fMarginMul = nMargin <= 1 ? 1.0F : (nMargin == 2 ? 1.5F : (11.0F + nMargin) / 8.0F);
      float fK = tRecord[_GAMES] < m_nPlacementGames ? m_fPlacementK : m_fK;
      int nDelta = Math.round(fK * fMarginMul * (fScore - fExpected));
      m_nLastOldElo = tRecord[_ELO];
      m_nLastOldRank = GetRankIndex(tRecord[_ELO]);
      m_nLastOldStep = GetStep(tRecord[_ELO]);
      nDelta = Math.max(nDelta, -tRecord[_ELO]); // jamais sous 0
      m_nLastDelta = nDelta;
      tRecord[_ELO] += nDelta;
      tRecord[_GAMES]++;
      if (fScore == 1.0F) {
         tRecord[_WINS]++;
      } else if (fScore == 0.5F) {
         tRecord[_DRAWS]++;
      } else {
         tRecord[_LOSSES]++;
      }

      tRecord[_PEAK] = Math.max(tRecord[_PEAK], tRecord[_ELO]);
      SaveRecords();
      GameObject.CrashLog("[mod] Elo " + GetPlayerName() + " : " + sWhat + " contre IA niveau " + Math.round(fLevel * 100.0F) / 100.0F + " (" + nAIElo + ") -> "
         + tRecord[_ELO] + " (" + FormatDelta(nDelta) + ")\n");
      ModSoloRank.Sync(); // [mod] pour le site
   }

   // réglage Classé : niveau dont l'Elo est le plus proche de celui du profil (+ RankedOffset)
   static int GetRankedLevel() {
      int nTarget = GetRecord()[_ELO] + m_nRankedOffset;
      int nBest = 1;

      for (int i = 2; i < m_nAIElo.length; i++) {
         if (Math.abs(m_nAIElo[i] - nTarget) < Math.abs(m_nAIElo[nBest] - nTarget)) {
            nBest = i;
         }
      }

      return nBest;
   }

   // réglage Classé : niveau fractionnaire (1.0 .. 10.0, plus au-delà de 1800) interpolé entre les Elo des niveaux (AIElo), pour que l'IA
   // monte un peu à chaque division (et à chaque match) au lieu de sauter d'un niveau tous les 200 Elo.
   // Ex. 450 Elo -> 3.25 (entre le niveau 3 à 400 et le niveau 4 à 600). Voir Strategy.FixDifficultyLevelF.
   static float GetRankedLevelF() {
      int nTarget = GetRecord()[_ELO] + m_nRankedOffset;
      int nMax = m_nAIElo.length - 1;
      if (nTarget <= m_nAIElo[1]) {
         return 1.0F;
      }

      for (int i = 1; i < nMax; i++) {
         if (nTarget < m_nAIElo[i + 1]) {
            int nSpan = m_nAIElo[i + 1] - m_nAIElo[i];
            return nSpan <= 0 ? (float)i : i + (float)(nTarget - m_nAIElo[i]) / nSpan;
         }
      }

      // [mod] au-delà de Légende : l'IA continue de monter (même écart d'Elo par niveau qu'entre 9 et 10),
      // jusqu'à ce que tous ses réglages soient au plafond (ModDifficulty.GetMaxLevelF)
      int nSpan = m_nAIElo[nMax] - m_nAIElo[nMax - 1];
      float fOver = nSpan <= 0 ? 0.0F : (float)(nTarget - m_nAIElo[nMax]) / nSpan;
      return Math.min(nMax + fOver, ModDifficulty.GetMaxLevelF());
   }

   // Elo de l'IA pour un niveau fractionnaire (interpolé entre deux niveaux)
   static float GetAIEloF(float fLevel) {
      Load();
      int nMax = m_nAIElo.length - 1;
      fLevel = Math.max(1.0F, fLevel);
      int nLo = (int)fLevel;
      if (nLo >= nMax) {
         // au-delà de Légende : même écart d'Elo par niveau qu'entre 9 et 10
         return m_nAIElo[nMax] + (fLevel - nMax) * (m_nAIElo[nMax] - m_nAIElo[nMax - 1]);
      }

      return m_nAIElo[nLo] + (fLevel - nLo) * (m_nAIElo[nLo + 1] - m_nAIElo[nLo]);
   }

   static int GetRankIndex(int nElo) {
      Load();
      int nRank = 0;

      for (int i = 0; i < m_nRanks; i++) {
         if (nElo >= m_nRankMin[i]) {
            nRank = i;
         }
      }

      return nRank;
   }

   static String GetRankName(int nRank) {
      return Text.Get("&EloRank" + nRank + "&");
   }

   // nombre de divisions d'un rang (1 = pas de division : dernier rang)
   private static int DivisionsOf(int nRank) {
      return nRank >= m_nRanks - 1 ? 1 : m_nDivisions;
   }

   // place dans le rang : 0 = division la plus basse
   private static int DivisionPos(int nElo, int nRank) {
      int nDivs = DivisionsOf(nRank);
      if (nDivs <= 1) {
         return 0;
      }

      int nWidth = Math.max(1, (m_nRankMin[nRank + 1] - m_nRankMin[nRank]) / nDivs);
      return Math.max(0, Math.min(nDivs - 1, (nElo - m_nRankMin[nRank]) / nWidth));
   }

   // division affichée : 3, 2, 1 (1 = la plus haute), 0 = pas de division
   static int GetDivision(int nElo) {
      int nRank = GetRankIndex(nElo);
      int nDivs = DivisionsOf(nRank);
      return nDivs <= 1 ? 0 : nDivs - DivisionPos(nElo, nRank);
   }

   // palier (rang + division) : sert à « Promu » / « Rétrogradé » et au choix du badge
   static int GetStep(int nElo) {
      int nRank = GetRankIndex(nElo);
      return nRank * _MAX_DIVS + DivisionPos(nElo, nRank);
   }

   // « Bronze 2 », « Challenger »
   static String GetRankLabel(int nElo) {
      int nDiv = GetDivision(nElo);
      return GetRankName(GetRankIndex(nElo)) + (nDiv > 0 ? " " + nDiv : "");
   }

   private static String FormatDelta(int nDelta) {
      return nDelta >= 0 ? "+" + nDelta : "" + nDelta;
   }

   // menu principal : « Argent - 1032 Elo (12V 3N 5D) »
   static String GetSummary() {
      int[] tRecord = GetRecord();
      return GetRankLabel(tRecord[_ELO]) + " - " + tRecord[_ELO] + " Elo  (" + tRecord[_WINS] + Text.Get("&EloWinsAbr&") + " "
         + tRecord[_DRAWS] + Text.Get("&EloDrawsAbr&") + " " + tRecord[_LOSSES] + Text.Get("&EloLossesAbr&") + ")";
   }

   static String FormatLastDelta() {
      return FormatDelta(m_nLastDelta);
   }

   static int GetLastNewElo() {
      return m_nLastOldElo + m_nLastDelta;
   }

   // colore le texte avec la couleur d'un rang
   static void SetRankColor(UIStatic cStatic, int nRank) {
      cStatic.SetTextColor(m_fRankColor[nRank][0], m_fRankColor[nRank][1], m_fRankColor[nRank][2]);
   }

   // colore le texte avec la couleur du rang actuel
   static void SetRankColor(UIStatic cStatic) {
      SetRankColor(cStatic, GetRank());
   }

   // rang actuel du profil
   static int GetRank() {
      return GetRankIndex(GetRecord()[_ELO]);
   }

   // Elo actuel du profil
   static int GetElo() {
      return GetRecord()[_ELO];
   }

   // meilleur rang atteint par le profil (succès)
   static int GetPeakRank() {
      return GetRankIndex(GetRecord()[_PEAK]);
   }

   // charge les badges (RankBadge dans elo.scr) dans la fenêtre qui les affiche, un par palier (GetStep) ;
   // sans badge propre, une division prend celui du rang entier (division 0)
   static UITexture[] LoadBadges(UIWindow cWnd) {
      Load();
      UITexture[] tBadges = new UITexture[m_nRanks * _MAX_DIVS];

      for (int r = 0; r < m_nRanks; r++) {
         for (int d = 0; d < DivisionsOf(r); d++) {
            int i = r * _MAX_DIVS + d;
            String sFile = ModLang.Asset(m_sStepBadge[i] != null ? m_sStepBadge[i] : m_sRankBadge[r]); // [mod] badge traduit
            if (sFile != null) {
               tBadges[i] = new UITexture(sFile, 128.0F, 128.0F, 0.0F, 0.0F, 128.0F, 128.0F);
               tBadges[i].m_cWindow = cWnd;
               tBadges[i].m_nId = cWnd.AddTexture(sFile);
            }
         }
      }

      return tBadges;
   }

   // affiche le badge d'un palier (GetStep), ou masque la fenêtre (nStep < 0 ou pas de badge)
   static void SetBadge(UIWindow cWnd, UITexture[] tBadges, int nStep) {
      if (cWnd == null || tBadges == null) {
         return;
      }

      if (nStep >= 0 && nStep < tBadges.length && tBadges[nStep] != null) {
         cWnd.SetTexture(tBadges[nStep]);
         cWnd.SetTextureAlpha(1.0F);
      } else {
         cWnd.SetTextureAlpha(0.0F);
      }
   }
}
