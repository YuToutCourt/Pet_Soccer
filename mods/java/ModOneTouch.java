// [mod] Reprise en première intention (« strzał z pierwszej piłki ») : le joueur humain qui appuie sur tir juste avant
// qu'un ballon à ras de terre lui arrive frappe au contact, sans le temps de contrôle (przyjecie_dol).
// Le jeu d'origine n'armait la touche que pour une tête (m_bHeadShot) et l'effaçait sur un ballon au sol.
// L'IA reprend aussi une passe d'un coéquipier près du but (OneTouchAIChance, OneTouchAIDist).
// Réglages dans data\roles.scr : OneTouch, OneTouchKeyTime, OneTouchDeviation, OneTouchSpeed, OneTouchAI* (notes/tactics.md).
class ModOneTouch {
   private static boolean m_bLoaded = false;
   private static boolean m_bEnabled = true;
   private static float m_fKeyTime = 0.5F; // la touche tir reste armée ce temps (secondes) avant l'arrivée du ballon
   private static float m_fDeviation = 1.25F; // dispersion d'une reprise x ce facteur (1 = comme un tir après contrôle)
   private static float m_fSpeed = 1.0F; // vitesse d'une reprise x ce facteur (moins de 1 = le gardien a plus de temps)
   private static float m_fAIChance = 0.0F; // chance que l'IA reprenne une passe d'un coéquipier (0 à 1)
   private static float m_fAIDist = 1200.0F; // l'IA ne reprend qu'à moins de cette distance du but adverse
   private static boolean m_bKicking = false; // Kick : la frappe d'une reprise est en cours (Ball.KickTo / KickToLob)

   private static boolean m_bComputing = false; // GetShotDescription calcule une reprise
   private static AIFootBaller.Shot m_cShot = null; // reprise décidée par Armed, frappée par Kick
   private static AIFootBaller m_cShotFB = null;

   static void Load() {
      if (m_bLoaded) {
         return;
      }

      m_bLoaded = true;

      for (ParseKeyword key = GameObject.ParseFile(ModTactics._FILE); key != null; key = key.GetNext()) {
         if (key.Equals("OneTouch")) {
            m_bEnabled = key.GetIParam(0) != 0;
         } else if (key.Equals("OneTouchKeyTime")) {
            m_fKeyTime = key.GetFParam(0);
         } else if (key.Equals("OneTouchDeviation")) {
            m_fDeviation = key.GetFParam(0);
         } else if (key.Equals("OneTouchSpeed")) {
            m_fSpeed = key.GetFParam(0);
         } else if (key.Equals("OneTouchAIChance")) {
            m_fAIChance = key.GetFParam(0);
         } else if (key.Equals("OneTouchAIDist")) {
            m_fAIDist = key.GetFParam(0);
         }
      }
   }

   private static float Now() {
      return SoccerGame.GetSoccerModule().GetTime();
   }

   // InputDigital, touche tir : retient le moment de l'appui si le ballon est libre (en route vers un joueur)
   static void OnShotKey(AIFootBaller cActive) {
      if (cActive != null && !GameField.m_cBall.HasOwner()) {
         cActive.m_fOneTouchKey = Now();
      }
   }

   // ActionReceiveBall, ballon à ras de terre : vrai si ce joueur doit reprendre de volée au lieu de contrôler.
   // La reprise est calculée ici (null hors de portée de tir ou dos au but : contrôle normal)
   static boolean Armed(AIFootBaller cFB) {
      Load();
      m_cShot = null;
      m_cShotFB = null;
      float fKey = cFB.m_fOneTouchKey;
      cFB.m_fOneTouchKey = -100.0F;
      if (!m_bEnabled || cFB.IsGoalKeeper() || !AIMatch.IsMatchState(0)) {
         return false;
      }

      if (cFB.IsUserControled()) {
         float fSince = Now() - fKey;
         if (!cFB.m_bHeadShot && (fSince < 0.0F || fSince > m_fKeyTime)) {
            return false;
         }
      } else if (!TestMode() && !AIWants(cFB)) {
         return false;
      }

      // la dispersion de la tête ne doit pas s'appliquer : m_bHeadShot est remis à faux pendant le calcul
      boolean bHead = cFB.m_bHeadShot;
      cFB.m_bHeadShot = false;
      m_bComputing = true;
      AIFootBaller.Shot cShot = null;
      try {
         cShot = cFB.m_cStrategy.GetShotDescription(cFB);
      } finally {
         m_bComputing = false;
         cFB.m_bHeadShot = bHead;
      }

      if (cShot == null) {
         return false;
      }

      m_cShot = cShot;
      m_cShotFB = cFB;
      return true;
   }

   // joueur de l'IA : reprend une passe d'un coéquipier, près du but adverse, avec la chance OneTouchAIChance
   // (le reste du temps il contrôle comme à l'origine)
   private static boolean AIWants(AIFootBaller cFB) {
      if (m_fAIChance <= 0.0F) {
         return false;
      }

      AIFootBaller cFrom = GameField.m_cBall.m_cPrevOwner;
      if (cFrom == null || cFrom == cFB || cFrom.m_nTeam != cFB.m_nTeam) {
         return false;
      }

      if (cFB.m_cStrategy.GetOppGateDistance(cFB) > m_fAIDist) {
         return false;
      }

      return GameObject.RandomFloat(1.0F) < m_fAIChance;
   }

   // Ball.KickTo / KickToLob : multiplicateur de vitesse de la frappe en cours (1 hors reprise)
   static float SpeedMul() {
      return m_bKicking && m_fSpeed > 0.1F ? m_fSpeed : 1.0F;
   }

   // Strategy.GetShotDescription / GetActionDirForShot pendant le calcul d'une reprise
   static boolean Computing() {
      return m_bComputing;
   }

   static float Deviation() {
      Load();
      return m_fDeviation;
   }

   // tourne le joueur vers le but visé (au lieu de face au ballon), pour que l'animation parte dans le bon sens
   static void Face(AIFootBaller cFB) {
      if (m_cShot == null || m_cShotFB != cFB) {
         return;
      }

      Vector vDir = new Vector(m_cShot.m_vDest);
      vDir.Sub(cFB.GetPositionVectorVolatile());
      vDir.fY = 0.0F;
      if (vDir.Len() > 1.0F) {
         cFB.ChangeDirectionLogic(cFB.m_cStrategy.GetActionDir(cFB, vDir, false));
      }
   }

   // ballon attaché au receveur : la frappe part tout de suite (même chemin que le tir après l'animation, RealKick :
   // effets, gardien prévenu, tir compté dans les stats et la jauge SUPER)
   static void Kick(AIFootBaller cFB) {
      AIFootBaller.Shot cShot = m_cShot;
      AIFootBaller cShotFB = m_cShotFB;
      m_cShot = null;
      m_cShotFB = null;
      if (cShot == null || cShotFB != cFB || !cFB.HasBall()) {
         return;
      }

      cFB.SetShot(cShot);
      float fLobHeight = 70.0F * ETeams.GetLobThresholdMul(cFB.m_nAnimalType);
      cFB.m_cKick = new AIFootBaller.Kick(cFB);
      cFB.m_cKick.m_vDestPos = cShot.m_vDest;
      cFB.m_cKick.m_bShoot = true;
      cFB.m_cKick.m_bDefence = false;
      cFB.m_cKick.m_bLob = cShot.m_vDest.fY - cFB.TerrainHeight(cShot.m_vDest.fX, cShot.m_vDest.fZ) > fLobHeight;
      SoccerGame.game.GetCommentator().CommentShot(cFB);
      m_bKicking = true;
      try {
         cFB.RealKick();
      } finally {
         m_bKicking = false;
      }

      SoccerModule.m_cMatch.UnblockControlForFocus(cShot.m_vDest);
      cFB.SetKickMark();
      if (TestMode() || !cFB.IsUserControled()) {
         GameObject.CrashLog("[mod] reprise : " + cFB + " equipe " + cFB.m_nTeam + " a " + (int)cFB.m_cStrategy.GetOppGateDistance(cFB)
            + " du but, lob " + cFB.m_cKick.m_bLob + "\n");
      }
   }

   // tests sans clavier : OneTouchTest(1) dans debugconf.scr, les joueurs de l'IA reprennent aussi chaque ballon au sol
   // à portée de tir, et chaque reprise est écrite dans crash.log
   private static int m_nTest = -1;

   static boolean TestMode() {
      if (m_nTest < 0) {
         m_nTest = 0;
         for (ParseKeyword key = GameObject.ParseFile("debugconf.scr"); key != null; key = key.GetNext()) {
            if (key.Equals("OneTouchTest")) {
               m_nTest = key.GetIParam(0);
            }
         }
      }

      return m_nTest > 0;
   }
}
