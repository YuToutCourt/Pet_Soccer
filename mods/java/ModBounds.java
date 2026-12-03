import java.util.Hashtable;

// [mod] Joueurs IA qui sortent du terrain (todo.md, 2026-12-03). Le jeu d'origine ne borne pas la position des
// joueurs. Cause trouvée en IA contre IA : le but BACK_INSIDE (donné au porteur du ballon qui va sortir) fixait une
// seule fois une direction perpendiculaire au regard du joueur (ActionBackInside), qui pouvait l'emmener plus loin
// dehors ; une fois le ballon perdu, plus rien ne le ramenait. Ce module :
// - donne un point sûr dans le terrain (ActionBackInside y court désormais) ;
// - borne au terrain les destinations des joueurs de champ pendant le jeu (Strategy.GetActionDirToDest) ;
// - renvoie dans le terrain un joueur IA resté dehors (filet de sécurité) ;
// - avec DebugLog(1) dans roles.scr, écrit dans crash.log ce que faisaient les joueurs sortis.
class ModBounds {
   // au-delà de cette distance hors des lignes, le joueur est considéré comme sorti
   static final float _OUT_MARGIN = 80.0F;
   // temps passé dehors avant que le filet ne le renvoie (le tireur de touche reste un instant dehors)
   static final float _OUT_DELAY = 1.0F;
   // point sûr : à cette distance à l'intérieur des lignes
   static final float _INSIDE_DIST = 250.0F;
   // destinations hors du terrain ramenées sur la ligne (pas plus loin : un ballon en jeu près de la ligne reste visé tel quel)
   static final float _DEST_MARGIN = 0.0F;

   private static AIMatch m_cMatch = null;
   private static Hashtable m_tNextLog = new Hashtable();
   private static Hashtable m_tOutSince = new Hashtable();
   private static Hashtable m_tNextSend = new Hashtable();

   // distance (positive) du point hors du terrain, 0 s'il est dedans
   static float OutDistance(Vector v) {
      float fX = v.fX - GameField.vFieldLogicalStart.fX;
      float fZ = v.fZ - GameField.vFieldLogicalStart.fZ;
      float fOut = 0.0F;
      fOut = Math.max(fOut, -fX);
      fOut = Math.max(fOut, fX - GameField.fLineOutTop);
      fOut = Math.max(fOut, -fZ);
      fOut = Math.max(fOut, fZ - GameField.fLineEnd);
      return fOut;
   }

   // copie du point ramenée à fMargin à l'intérieur des lignes (même hauteur)
   static Vector ClampInside(Vector v, float fMargin) {
      Vector r = new Vector(v);
      float fX = v.fX - GameField.vFieldLogicalStart.fX;
      float fZ = v.fZ - GameField.vFieldLogicalStart.fZ;
      fX = Math.max(fMargin, Math.min(GameField.fLineOutTop - fMargin, fX));
      fZ = Math.max(fMargin, Math.min(GameField.fLineEnd - fMargin, fZ));
      r.fX = GameField.vFieldLogicalStart.fX + fX;
      r.fZ = GameField.vFieldLogicalStart.fZ + fZ;
      return r;
   }

   // point du terrain le plus proche du joueur, un peu à l'intérieur
   static Vector InsidePoint(FootBaller cFB) {
      return ClampInside(cFB.GetPosition(), _INSIDE_DIST);
   }

   // joueur de champ qui n'a aucune raison d'être hors du terrain (ni tireur de touche ni action spéciale)
   static boolean IsChecked(AIFootBaller cFB) {
      if (cFB.IsGoalKeeper() || cFB.IsReferee() || cFB.HasSpecialGoal() || !cFB.m_bInited || !cFB.m_bLiving) {
         return false;
      }

      AIMatch cMatch = SoccerModule.m_cMatch;
      return cMatch != null && cFB != cMatch.m_cSpecialFB;
   }

   // joueur dirigé au clavier : on ne touche pas à ses déplacements
   static boolean IsHumanControlled(AIFootBaller cFB) {
      return cFB.m_cTeam != null && cFB.m_cTeam.m_bUserControled && cFB.HasFocus();
   }

   // destination d'un déplacement de l'IA, bornée au terrain pendant le jeu (Strategy.GetActionDirToDest)
   static Vector ClampDest(FootBaller cFB, Vector vDest) {
      if (vDest == null || !(cFB instanceof AIFootBaller) || !AIMatch.IsMatchState(0)) {
         return vDest;
      }

      AIFootBaller fb = (AIFootBaller)cFB;
      if (!IsChecked(fb) || OutDistance(vDest) <= 0.0F) {
         return vDest;
      }

      return ClampInside(vDest, _DEST_MARGIN);
   }

   // appelé à chaque mise à jour d'un joueur IA
   static void Update(AIFootBaller cFB) {
      if (!AIMatch.IsMatchState(0) || !IsChecked(cFB)) {
         return;
      }

      if (SoccerModule.m_cMatch != m_cMatch) {
         m_cMatch = SoccerModule.m_cMatch;
         m_tNextLog.clear();
         m_tOutSince.clear();
         m_tNextSend.clear();
      }

      float fOut = OutDistance(cFB.GetPosition());
      if (fOut < _OUT_MARGIN) {
         m_tOutSince.remove(cFB);
         return;
      }

      float fNow = SoccerGame.GetSoccerModule().GetTime();
      Float fSince = (Float)m_tOutSince.get(cFB);
      if (fSince == null) {
         m_tOutSince.put(cFB, new Float(fNow));
         fSince = new Float(fNow);
      }

      if (ModTactics.IsDebug()) {
         Log(cFB, fOut, fNow);
      }

      // filet : dehors depuis un moment, sans ballon, ballon en jeu, pas au clavier
      if (fNow - fSince.floatValue() < _OUT_DELAY || cFB.HasBall() || GameField.m_cBall.IsOutside() || IsHumanControlled(cFB)) {
         return;
      }

      Float fNext = (Float)m_tNextSend.get(cFB);
      if (fNext != null && fNow < fNext.floatValue()) {
         return;
      }

      m_tNextSend.put(cFB, new Float(fNow + 1.0F));
      Vector vInside = InsidePoint(cFB);
      Goal g = cFB.m_cDecContext != null ? cFB.m_cDecContext.m_cGoal : null;
      if (g != null && g.m_nId == 4) {
         // déjà en BACK_INSIDE : on corrige juste la direction
         cFB.ChangeDirectionLogic(cFB.m_cStrategy.GetActionDirToDest(cFB, vInside, false));
         cFB.ChangeActivity("Bieganie");
      } else {
         // retour en position vers le point sûr (même événement que AIFootBaller.Update)
         cFB.m_cAISystem.RequestEvent(cFB, 1, vInside);
      }

      if (ModTactics.IsDebug()) {
         GameObject.CrashLog("[mod] hors terrain " + cFB.m_cTeam.m_sName + " n" + cFB.m_nNumberInTeam + " renvoye dans le terrain"
            + (g != null && g.m_nId == 4 ? " (direction corrigee)" : " (retour en position)") + "\n");
      }
   }

   private static void Log(AIFootBaller cFB, float fOut, float fNow) {
      Float fNext = (Float)m_tNextLog.get(cFB);
      if (fNext != null && fNow < fNext.floatValue()) {
         return;
      }

      m_tNextLog.put(cFB, new Float(fNow + 1.0F));
      Goal g = cFB.m_cDecContext != null ? cFB.m_cDecContext.m_cGoal : null;
      Vector v = GameField.WorldToField(cFB.GetPosition());
      GameObject.CrashLog("[mod] hors terrain " + cFB.m_cTeam.m_sName + " n" + cFB.m_nNumberInTeam
         + " de " + (int)fOut
         + " pos " + (int)v.fX + "/" + (int)GameField.fLineOutTop + " " + (int)v.fZ + "/" + (int)GameField.fLineEnd
         + " but " + (g != null ? g.getClass().getName() + "(" + g.m_nId + (g.m_bReached ? ",atteint" : "") + ")" : "aucun")
         + " activite " + cFB.GetActivity()
         + (cFB.IsActive() ? " actif" : "")
         + (cFB.HasFocus() ? " focus" : "")
         + (cFB.HasBall() ? " ballon" : "")
         + (cFB.IsHelpAttacker() ? " aide" : "")
         + (cFB.IsHelpBallAttacker() ? " aide-ballon" : "")
         + (cFB.IsSelDestTracker() ? " suivi-dest" : "")
         + (cFB.IsStabilization() ? " stabilisation" : "")
         + (ModMovement.IsRunning(cFB) ? " course" : "")
         + (ModSupers.IsPushed(cFB) ? " pousse" : "")
         + (cFB == SoccerModule.m_cMatch.m_cLastSpecialFB ? " dernier-tireur" : "")
         + (GameField.m_cBall.IsOutside() ? " ballon-dehors" : "")
         + " t " + (int)fNow + "\n");
   }
}
