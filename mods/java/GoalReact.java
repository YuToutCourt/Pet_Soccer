public class GoalReact extends Goal {
   boolean m_bFalling = false;
   boolean m_bFirstPartDone = false;
   AIFootBaller m_cOpponent = null;

   public void CalculateZ(AIFootBaller cFBaller) {
      super.m_fZ = 1.0F;
   }

   public void InitTest(AIFootBaller cFBaller) {
      Object cObj = cFBaller.m_cDecContext.m_cObject;
      if (cObj instanceof AIFootBaller) {
         this.m_cOpponent = (AIFootBaller)cObj;
      }

      super.m_bInited = true;
   }

   public boolean TheSameEvent(AIFootBaller cFBaller) {
      return true;
   }

   GoalReact() {
      super.m_bFight = true;
      super.m_bCanBreak = false;
   }

   public void ActionAfterFalling(AIFootBaller cFBaller) {
   }

   boolean GoalTest(AIFootBaller cFBaller) {
      if (!super.m_bInited) {
         return false;
      }

      if (cFBaller.Done()) {
         if (cFBaller.m_bIsFalling) {
            if (!this.m_bFirstPartDone) {
               cFBaller.SetNoDone();
               if (this instanceof GoalReceiveBall && cFBaller.m_bSuperShotMovement) {
                  cFBaller.SetPhysicsType(5);
                  cFBaller.SetSpeedValue(0.0F);
                  cFBaller.m_bSuperShotMovement = false;
               }

               this.ActionAfterFalling(cFBaller);
               cFBaller.ChangeActivity("Powstanie");
               this.m_bFirstPartDone = true;
               return false;
            } else {
               return true;
            }
         } else {
            return true;
         }
      } else {
         return false;
      }
   }

   void ActionAfterReached(AIFootBaller cFBaller) {
      if (cFBaller.IsUserControled()
         && !cFBaller.IsGoalKeeper()
         && AIMatch.IsMatchState(0)
         && !SoccerModule.m_cMatch.IsStabilizationNew()
         && !cFBaller.HasSpecialGoal()) {
         cFBaller.ChangeActivity("Stanie");
         cFBaller.m_cTeam.SetFocus(cFBaller, false);
      } else {
         cFBaller.ChangeActivity("Stanie");
      }

      if (cFBaller.m_bHasToInteria && !cFBaller.IsUserControled()) {
         cFBaller.DisableCallMethod("ClearReact");
         // [mod] après un contrôle de la poitrine de l'IA : ChestDelay (roles.scr) au lieu de BallTakenInteria
         float fInteria = cFBaller.m_bChestReact ? ModMovement.ChestDelay() : cFBaller.m_cStrategy.m_fBallTakenInteria;
         cFBaller.m_bChestReact = false;
         cFBaller.CallMethodIn("ClearReact", fInteria);
      } else {
         cFBaller.StopIdle();
         cFBaller.ResetFight();
      }

      if (cFBaller.HasBall()
         && !cFBaller.IsUserControled()
         && !cFBaller.IsGoalKeeper()
         && !cFBaller.m_bHeadShot
         && !cFBaller.HasSpecialGoal()
         && !SoccerModule.m_cMatch.IsWaiting()) {
         cFBaller.m_cAISystem.RequestEvent(cFBaller, 4, null);
      }
   }

   void delete() {
      this.m_cOpponent = null;
      super.delete();
   }
}
