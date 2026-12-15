// [mod] Interception des passes par l'IA (Intercept_level dans difficulty.scr, voir notes/tactics.md)
//
// Jeu d'origine : sur un ballon libre, l'IA prend le joueur le plus proche du POINT D'ARRIVÉE de la passe
// (AITeam.FindNearest) et l'y envoie après son temps de réaction. Elle ne coupe jamais la trajectoire, et le receveur
// d'une passe lente l'attend sans bouger au point d'arrivée.
//
// Ici, tant que le ballon file vers son point d'arrivée (vitesse constante jusque-là, Ball.UpdateSpeed), on prédit sa
// trajectoire et on cherche, pour chaque joueur, le premier point où il peut être avant le ballon (à hauteur de pied
// ou de poitrine pour un lob) :
// - passe adverse : si un de nos joueurs coupe la trajectoire avant qu'un adversaire ait le ballon, il y va ;
// - notre passe : si elle est lente ou si un adversaire peut la couper, le receveur vient au-devant du ballon
//   (sauf passe dans la course de ModMovement, où il doit rester dans sa course).
// Équipes IA seulement. Intercept_level = chance (0..1) que l'IA lise une passe ; 0 = jeu d'origine.
class ModIntercept {
   private static final float _STEP = 0.05F; // pas de la prédiction (secondes)
   private static final float _REACT = 0.15F; // l'IA part au plus tôt ce temps après la passe
   private static final float _TURN = 0.1F; // démarrage / demi-tour du joueur
   private static final float _MARGIN = 0.1F; // il faut arriver sur la trajectoire avant l'adversaire de cette marge
   private static final float _SLOW = 1000.0F; // passe « lente » (passe courte : 800, moyenne : 1200)
   private static final float _GAIN = 0.25F; // le receveur ne vient au-devant que s'il gagne au moins ce temps
   private static final float _REPLAN = 120.0F; // nouvel ordre si le point de rencontre bouge de plus que ça
   private static final float _NONE = 1000.0F;
   private static AIFootBaller[] m_cFB = new AIFootBaller[2];
   private static Vector[] m_vPoint = new Vector[2];
   private static float[] m_fKick = new float[]{-1.0F, -1.0F}; // Ball.m_fLossTime de la passe lue (un tirage par passe)
   private static boolean[] m_bRead = new boolean[2];
   private static int m_nOrders = 0;
   private static boolean[] m_bOrdered = new boolean[2]; // un ordre a été donné pour la passe en cours (trace du résultat)
   private static boolean[] m_bOrderOwn = new boolean[2];
   // résultat de Earliest
   private static float m_fX = 0.0F;
   private static float m_fZ = 0.0F;
   private static AIFootBaller m_cWho = null;

   private static int Index(Team cTeam) {
      return cTeam == SoccerModule.m_cMatch.GetTeam(0) ? 0 : 1;
   }

   private static Team Opponents(Team cTeam) {
      Team t0 = SoccerModule.m_cMatch.GetTeam(0);
      return cTeam == t0 ? SoccerModule.m_cMatch.GetTeam(1) : t0;
   }

   private static void Clear(int t) {
      m_cFB[t] = null;
      m_vPoint[t] = null;
   }

   // vitesse de course d'un joueur (FBSpeed d'ai_params.scr x stat Vitesse de son équipe x bonus IA)
   private static float RunSpeed(FootBaller cFB, boolean bAI) {
      float f = Strategy.m_fFBSpeed > 0.0F ? Strategy.m_fFBSpeed : 420.0F;
      f *= ETeams.GetSpeedMul(cFB.m_nAnimalType);
      if (bAI) {
         f *= ModDifficulty.GetAISpeedMul();
      }

      return Math.max(f, 100.0F);
   }

   // Premier instant (depuis maintenant) où un joueur de cTeam peut être sur la trajectoire avant le ballon, ou _NONE.
   // Ballon : (fX0, fZ0) + (fUX, fUZ) x fV x s, hauteur fH0 + fVY x s - fG x s² / 2, jusqu'à fEnd.
   // cOnly : seul ce joueur compte. fDelay : temps avant de pouvoir partir (réaction). Le gardien ne compte que chez
   // l'adversaire. Remplit m_fX, m_fZ, m_cWho.
   private static float Earliest(Team cTeam, boolean bOurs, AIFootBaller cOnly, float fDelay, float fX0, float fZ0, float fUX, float fUZ, float fV,
      float fH0, float fVY, float fG, float fEnd) {
      float fBest = _NONE;
      m_cWho = null;

      for (int i = 0; i < cTeam.m_vFootBallers.size(); i++) {
         AIFootBaller c = (AIFootBaller)cTeam.m_vFootBallers.elementAt(i);
         if (c.IsReferee() || cOnly != null && c != cOnly) {
            continue;
         }

         if (bOurs && (c.IsGoalKeeper() || c.Busy() || c == SoccerModule.m_cMatch.m_cActiveLossFB)) {
            continue;
         }

         Vector p = c.GetPositionVectorVolatile();
         float fPX = p.fX;
         float fPZ = p.fZ;
         float fSpeed = RunSpeed(c, bOurs);
         float fReach = Math.max(c.fCanAttachBallDistance, 40.0F);
         float fTop = c.fHeight + c.m_cStrategy.m_fReceiveBrust;

         for (float s = _STEP; s <= fEnd && s < fBest; s += _STEP) {
            float h = fH0 + fVY * s - fG * s * s / 2.0F;
            if (h > fTop) {
               continue;
            }

            float bx = fX0 + fUX * fV * s;
            float bz = fZ0 + fUZ * fV * s;
            float dx = bx - fPX;
            float dz = bz - fPZ;
            float d = (float)Math.sqrt(dx * dx + dz * dz) - fReach;
            float tRun = d <= 0.0F ? 0.0F : d / fSpeed + _TURN + fDelay;
            if (tRun <= s) {
               fBest = s;
               m_fX = bx;
               m_fZ = bz;
               m_cWho = c;
               break;
            }
         }
      }

      return fBest;
   }

   // AITeam.UpdateGame, à chaque mise à jour : trace (DebugLog) de qui a le ballon après un ordre d'interception
   static void Watch(AITeam cTeam) {
      int t = Index(cTeam);
      Ball b = GameField.m_cBall;
      if (m_bOrdered[t] && b != null && b.HasOwner()) {
         // trace : le ballon a trouvé un porteur après un ordre
         m_bOrdered[t] = false;
         if (ModTactics.IsDebug()) {
            FootBaller o = b.GetOwner();
            GameObject.CrashLog("[mod] intercept resultat " + cTeam.m_sName + (m_bOrderOwn[t] ? " au-devant " : " coupe ")
               + (o != null && o.m_nTeam == cTeam.m_nSide ? "garde" : "perdu") + "\n");
         }
      }
   }

   // AITeam.UpdateGame, ballon libre : renvoie le joueur envoyé couper la trajectoire (devenu le joueur actif), ou null
   // pour la logique d'origine.
   static AIFootBaller Update(AITeam cTeam) {
      int t = Index(cTeam);
      Ball b = GameField.m_cBall;
      if (cTeam.m_bUserControled
         || !AIMatch.IsMatchState(0)
         || b == null
         || b.HasOwner()
         || b.IsShooted()
         || b.IsSuperShot()
         || b.IsDestReached()
         || !b.IsMoving()) {
         Clear(t);
         return null;
      }

      float fChance = ModDifficulty.GetIntercept();
      if (fChance <= 0.0F) {
         Clear(t);
         return null;
      }

      if (b.m_fLossTime != m_fKick[t]) {
         m_fKick[t] = b.m_fLossTime;
         m_bRead[t] = GameObject.RandomFloat(1.0F) < fChance;
         Clear(t);
      }

      if (!m_bRead[t]) {
         return null;
      }

      boolean bOwnPass = cTeam.IsPrevOwner();
      Vector vDest = GameField.GetDestPos();
      // centre adverse près de notre but : c'est AITeam.DefendCross qui s'en occupe
      if (!bOwnPass && b.m_bLastLobbed && ModTactics.IsCrossDefenceOn() && ModTactics.Depth(cTeam.m_nSide, vDest) <= ModTactics.m_fCrossZone) {
         Clear(t);
         return null;
      }

      Vector p0 = b.GetPositionVectorVolatile();
      Vector vVel = b.GetSpeed();
      float fV = (float)Math.sqrt(vVel.fX * vVel.fX + vVel.fZ * vVel.fZ);
      float dx = vDest.fX - p0.fX;
      float dz = vDest.fZ - p0.fZ;
      float fL = (float)Math.sqrt(dx * dx + dz * dz);
      // ballon presque arrivé, arrêté, ou dévié (il ne va plus vers le point d'arrivée) : logique d'origine
      if (fV < 100.0F || fL < 150.0F || (vVel.fX * dx + vVel.fZ * dz) / (fV * fL) < 0.95F) {
         Clear(t);
         return null;
      }

      float fUX = dx / fL;
      float fUZ = dz / fL;
      float fEnd = fL / fV;
      float fH0 = p0.fY - b.TerrainHeight(p0.fX, p0.fZ) - b.fBallRadius;
      float fVY = b.GetFallSpeed().fY;
      float fG = 10.0F * b.GetMass();
      if (fH0 < 0.0F) {
         fH0 = 0.0F;
      }

      float fDelay = Math.max(0.0F, _REACT - b.GetLossTime());
      AIFootBaller cOnly = null;
      if (bOwnPass) {
         // notre passe : seul le receveur (joueur actif) vient au-devant ; passe dans la course : il garde sa course
         cOnly = (AIFootBaller)cTeam.m_cActiveFootBaller;
         if (cOnly == null || cOnly.IsGoalKeeper() || ModMovement.IsMeetFB(cOnly)) {
            Clear(t);
            return null;
         }
      }

      float sThem = Earliest(Opponents(cTeam), false, null, 0.0F, p0.fX, p0.fZ, fUX, fUZ, fV, fH0, fVY, fG, fEnd);
      float sUs = Earliest(cTeam, true, cOnly, fDelay, p0.fX, p0.fZ, fUX, fUZ, fV, fH0, fVY, fG, fEnd);
      AIFootBaller c = m_cWho;
      boolean bGo;
      if (bOwnPass) {
         // lente ou menacée, et le receveur y gagne vraiment du temps
         bGo = c != null && (fV <= _SLOW || sThem < fEnd) && sUs < fEnd - _GAIN;
      } else {
         bGo = c != null && sUs + _MARGIN < sThem;
      }

      if (!bGo) {
         Clear(t);
         return null;
      }

      Vector vPoint = new Vector(m_fX, c.GetPositionVectorVolatile().fY, m_fZ);
      if (cTeam.m_cActiveFootBaller != c) {
         cTeam.SetActive(c);
      }

      boolean bNew = m_cFB[t] != c || m_vPoint[t] == null || Dist2D(m_vPoint[t], vPoint) > _REPLAN;
      if (bNew || !c.HasGoal(3)) {
         cTeam.m_cAISystem.RequestEvent(c, 2, vPoint);
         m_cFB[t] = c;
         m_vPoint[t] = vPoint;
         m_nOrders++;
         m_bOrdered[t] = true;
         m_bOrderOwn[t] = bOwnPass;
         if (ModTactics.IsDebug() && bNew) {
            GameObject.CrashLog("[mod] intercept " + cTeam.m_sName + " n" + c.m_nNumberInTeam + (bOwnPass ? " au-devant" : " coupe") + " a "
               + (int)(sUs * 100.0F) / 100.0F + " s (adv " + (sThem >= _NONE ? "-" : "" + (int)(sThem * 100.0F) / 100.0F) + " s, arrivee "
               + (int)(fEnd * 100.0F) / 100.0F + " s, ballon " + (int)fV + ")\n");
         }
      }

      return c;
   }

   private static float Dist2D(Vector a, Vector b) {
      float dx = a.fX - b.fX;
      float dz = a.fZ - b.fZ;
      return (float)Math.sqrt(dx * dx + dz * dz);
   }

   static int Orders() {
      return m_nOrders;
   }
}
