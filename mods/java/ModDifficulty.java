// [mod] Niveaux de difficulté 8..10 et bonus de l'IA, lus dans data\difficulty.scr (voir notes/difficulty.md)
class ModDifficulty {
   static final String _FILE = "data\\difficulty.scr";
   static final int _MAX_LEVEL = 10;
   // mot-clé = nom + "_level", ex. AttackInteria_level(8, 0.35)
   static final String[] _PARAMS = new String[]{
      "AttackInteria", "FreeBallInteria", "BallTakenInteria", "FeintChance", "FeintChance_AI", "SuperUpgradeTime",
      "PassChoiceCoef", "ValidPosDeviation", "ShotOpportunity", "MaxShotDeviation", "GKNoticeTime",
      "AIShotDeviation", "AISpeedMul", "AIShotPowerMul", "Marking", "MarkDistance", "Intercept"
   };
   static final int _AI_SHOT_DEVIATION = 11;
   static final int _AI_SPEED_MUL = 12;
   static final int _AI_SHOT_POWER_MUL = 13;
   static final int _MARKING = 14;
   static final int _MARK_DISTANCE = 15;
   static final int _INTERCEPT = 16;
   private static float[][] m_fValues = new float[_PARAMS.length][_MAX_LEVEL + 1];
   private static boolean[][] m_bDefined = new boolean[_PARAMS.length][_MAX_LEVEL + 1];
   private static boolean m_bLoaded = false;
   private static int m_nLevel = 0;
   // [mod] Classé : niveau fractionnaire = m_nLevel + m_fBlend vers m_nLevelHi (Strategy.FixDifficultyLevelF)
   private static int m_nLevelHi = 0;
   private static float m_fBlend = 0.0F;
   // [mod] Classé au-delà de Légende (Elo > 1800) : niveaux au-dessus de 10. Chaque réglage qui a un plafond
   // (Param_max dans difficulty.scr) continue au rythme du niveau 9 -> 10 jusqu'à son plafond.
   private static float[] m_fMax = new float[_PARAMS.length];
   private static boolean[] m_bHasMax = new boolean[_PARAMS.length];
   private static float m_fOver = 0.0F;

   static void SetBlend(int nLo, int nHi, float fBlend) {
      m_nLevel = nLo;
      m_nLevelHi = nHi;
      m_fBlend = fBlend;
      m_fOver = 0.0F;
   }

   // niveau au-delà de 10 (ex. 0.5 = niveau 10.5), appelé par Strategy.FixDifficultyLevelF après FixDifficultyLevel(10)
   static void SetOver(float fOver) {
      m_nLevel = _MAX_LEVEL;
      m_nLevelHi = _MAX_LEVEL;
      m_fBlend = 0.0F;
      m_fOver = Math.max(0.0F, fOver);
   }

   // valeur du réglage p au niveau 10 + fOver : pente du niveau 9 -> 10, arrêtée au plafond Param_max.
   // Sans plafond (ou sans valeur aux niveaux 9 et 10), le réglage reste à fBase (sa valeur au niveau 10).
   static float OverValue(int p, float fOver, float fBase) {
      Load();
      if (fOver <= 0.0F || !m_bHasMax[p] || !m_bDefined[p][_MAX_LEVEL] || !m_bDefined[p][_MAX_LEVEL - 1]) {
         return fBase;
      }

      float v10 = m_fValues[p][_MAX_LEVEL];
      float fSlope = v10 - m_fValues[p][_MAX_LEVEL - 1];
      float v = v10 + fOver * fSlope;
      return fSlope < 0.0F ? Math.max(v, Math.min(m_fMax[p], v10)) : Math.min(v, Math.max(m_fMax[p], v10));
   }

   // niveau où tous les réglages plafonnés ont atteint leur plafond (10 si aucun) : l'IA ne monte plus au-delà
   static float GetMaxLevelF() {
      Load();
      float fMax = (float)_MAX_LEVEL;

      for (int p = 0; p < _PARAMS.length; p++) {
         if (m_bHasMax[p] && m_bDefined[p][_MAX_LEVEL] && m_bDefined[p][_MAX_LEVEL - 1]) {
            float v10 = m_fValues[p][_MAX_LEVEL];
            float fSlope = v10 - m_fValues[p][_MAX_LEVEL - 1];
            float fSteps = fSlope == 0.0F ? 0.0F : (m_fMax[p] - v10) / fSlope;
            if (fSteps > 0.0F) {
               fMax = Math.max(fMax, _MAX_LEVEL + fSteps);
            }
         }
      }

      return fMax;
   }

   private static float ValueAt(int p, int nLevel, float fDefault) {
      return nLevel >= 1 && nLevel <= _MAX_LEVEL && m_bDefined[p][nLevel] ? m_fValues[p][nLevel] : fDefault;
   }

   static void Load() {
      if (m_bLoaded) {
         return;
      }

      m_bLoaded = true;
      ParseKeyword root = GameObject.ParseFile(_FILE);
      if (root == null) {
         GameObject.CrashLog("[mod] " + _FILE + " absent, niveaux 8-10 = niveau 7\n");
         return;
      }

      for (ParseKeyword key = root; key != null; key = key.GetNext()) {
         for (int p = 0; p < _PARAMS.length; p++) {
            if (key.Equals(_PARAMS[p] + "_max")) {
               m_fMax[p] = key.GetFParam(0);
               m_bHasMax[p] = true;
            }

            if (key.Equals(_PARAMS[p] + "_level")) {
               int nLevel = key.GetIParam(0);
               if (nLevel >= 1 && nLevel <= _MAX_LEVEL) {
                  m_fValues[p][nLevel] = key.GetFParam(1);
                  m_bDefined[p][nLevel] = true;
               } else {
                  GameObject.CrashLog("[mod] difficulty : niveau hors limites " + _PARAMS[p] + "(" + nLevel + ")\n");
               }
            }
         }
      }

      GameObject.CrashLog("[mod] difficulte chargee depuis " + _FILE + "\n");
   }

   // appelé par Strategy.FixDifficultyLevel après les valeurs d'ai_params.scr (niveau 7 pour 8..10)
   static void Apply(Strategy s, int nLevel) {
      Load();
      m_nLevel = nLevel;
      m_nLevelHi = nLevel;
      m_fBlend = 0.0F;
      m_fOver = 0.0F;
      if (nLevel < 1 || nLevel > _MAX_LEVEL) {
         return;
      }

      for (int p = 0; p < _AI_SHOT_DEVIATION; p++) {
         if (m_bDefined[p][nLevel]) {
            float v = m_fValues[p][nLevel];
            switch (p) {
               case 0:
                  Strategy.m_fAttackInteria = v;
                  break;
               case 1:
                  Strategy.m_fFreeBallInteria = v;
                  break;
               case 2:
                  s.m_fBallTakenInteria = v;
                  break;
               case 3:
                  s.m_fFeintChance = v;
                  break;
               case 4:
                  s.m_fFeintChance_AI = v;
                  break;
               case 5:
                  s.m_fSuperUpgradeTime = v;
                  break;
               case 6:
                  s.m_fPassChoiceCoef = v;
                  break;
               case 7:
                  s.m_fValidPosDeviation = v;
                  break;
               case 8:
                  s.m_fShotOpportunity = v;
                  break;
               case 9:
                  s.m_fMaxShotDeviation = v;
                  break;
               case 10:
                  s.m_fGKNoticeTime = v;
            }
         }
      }

      GameObject.CrashLog("[mod] difficulte niveau " + nLevel + "\n");
   }

   private static float GetAI(int p) {
      return GetLevel(p, 1.0F);
   }

   // dispersion gauche-droite des tirs de l'IA (1.0 = jeu d'origine)
   static float GetAIShotDeviation() {
      return GetAI(_AI_SHOT_DEVIATION);
   }

   // vitesse de déplacement des équipes IA
   static float GetAISpeedMul() {
      return GetAI(_AI_SPEED_MUL) * ModSurvival.GetAISpeedMul(); // [mod] survie : bonus au-delà du niveau max
   }

   // stat Force du tireur × bonus de puissance si c'est l'IA qui tire, × triche « puissance de tir » (menu Mods) si c'est un humain
   static float GetShotPowerMul(AIFootBaller cShooter) {
      if (cShooter == null) {
         return 1.0F;
      }

      float fMul = ETeams.GetShotPowerMul(cShooter.m_nAnimalType);
      if (!cShooter.IsUserControled()) {
         fMul *= GetAI(_AI_SHOT_POWER_MUL) * ModSurvival.GetAIShotPowerMul(); // [mod] survie
      } else {
         fMul *= ModOptions.GetShotPowerMul();
      }

      return fMul;
   }

   private static float GetLevel(int p, float fDefault) {
      float v = ValueAt(p, m_nLevel, fDefault);
      if (m_fOver > 0.0F) {
         return OverValue(p, m_fOver, v);
      }

      if (m_fBlend > 0.0F && m_nLevelHi != m_nLevel) {
         v += m_fBlend * (ValueAt(p, m_nLevelHi, fDefault) - v);
      }

      return v;
   }

   // force du marquage des équipes IA (0 = jeu d'origine, 1 = marquage serré), voir ModTactics
   static float GetMarking() {
      return GetLevel(_MARKING, 0.0F);
   }

   // chance (0..1) que l'IA lise une passe pour couper sa trajectoire ou venir au-devant du ballon (0 = jeu d'origine),
   // voir ModIntercept
   static float GetIntercept() {
      return GetLevel(_INTERCEPT, 0.0F);
   }

   // distance entre le marqueur IA et son adversaire, côté but
   static float GetMarkDistance() {
      // entre un niveau sans marquage (4) et le premier qui marque (5) : distance du niveau 5, seule la force monte
      if (m_fBlend > 0.0F && !m_bDefined[_MARK_DISTANCE][Math.max(0, Math.min(m_nLevel, _MAX_LEVEL))]) {
         return ValueAt(_MARK_DISTANCE, m_nLevelHi, 150.0F);
      }

      return GetLevel(_MARK_DISTANCE, 150.0F);
   }
}
