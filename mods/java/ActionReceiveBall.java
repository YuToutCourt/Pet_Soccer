public class ActionReceiveBall extends ActionReact {
   public void Inner() {
      super.m_cAIFootBaller.StartIdle();
      super.m_cAIFootBaller.m_bHasToInteria = false;
      super.m_cAIFootBaller.m_bEmptyReact = false;
      Ball cBall = GameField.m_cBall;
      super.m_cAIFootBaller.m_bSuperShotMovement = false;
      if (cBall.IsSuperShot()) {
         super.m_cAIFootBaller.m_bIsFalling = true;
         super.m_cAIFootBaller.m_bJumping = false;
         super.m_cAIFootBaller.m_bHeadShot = false;
         if (super.m_cAIFootBaller.m_cStrategy.IsForwardToPos(super.m_cAIFootBaller, cBall.GetPosition())) {
            super.m_cAIFootBaller.SetReactType("upadek_w_tyl");
         } else {
            super.m_cAIFootBaller.SetReactType("upadek_w_przod");
         }

         super.m_cAIFootBaller.PlaySound("hitbysuper.wav");
         super.m_cAIFootBaller.PlayHitBySuperBallFX();
         super.Inner();
         if (super.m_cAIFootBaller.IsGoalKeeper()) {
            Vector vBallSpeed = GameField.m_cBall.GetSpeed();
            float fSpeed = vBallSpeed.Len() * 0.75F;
            vBallSpeed.Normalize();
            super.m_cAIFootBaller.SetSpeedDir(vBallSpeed);
            super.m_cAIFootBaller.SetSpeedValue(fSpeed);
            super.m_cAIFootBaller.m_bSuperShotMovement = true;
         }

         super.m_bDone = true;
      } else {
         float fAttachPos = cBall.GetPosition().Distance(super.m_cAIFootBaller.GetPosition());
         if (fAttachPos > super.m_cAIFootBaller.fCanAttachBallDistance) {
            fAttachPos = super.m_cAIFootBaller.fCanAttachBallDistance;
         }

         float fHeighPosDiff = cBall.GetPosition().fY - super.m_cAIFootBaller.GetPosition().fY;
         if (!GameField.m_cBall.IsMoving()) {
            super.m_cAIFootBaller.m_bIsFalling = false;
            super.m_cAIFootBaller.m_bJumping = false;
            super.m_cAIFootBaller.m_bHeadShot = false;
            this.AttachBall(fHeighPosDiff, fAttachPos, false);
            super.m_cAIFootBaller.m_bEmptyReact = true;
            super.Inner();
            super.m_bDone = true;
         } else {
            super.m_cAIFootBaller.m_bJumping = false;
            if (!super.m_cAIFootBaller.IsUserControled()) {
               super.m_cAIFootBaller.m_bHeadShot = false;
            }

            boolean bOneTouch = false;
            if (fHeighPosDiff < super.m_cAIFootBaller.fHeight + super.m_cAIFootBaller.m_cStrategy.m_fReceiveDown) {
               // [mod] ballon à ras de terre et touche tir pressée juste avant : reprise au contact (ModOneTouch),
               // sinon contrôle comme à l'origine
               bOneTouch = ModOneTouch.Armed(super.m_cAIFootBaller);
               super.m_cAIFootBaller.SetReactType(bOneTouch ? "strzal" : "przyjecie_dol");
               super.m_cAIFootBaller.m_bHeadShot = false;
            } else if (fHeighPosDiff < super.m_cAIFootBaller.fHeight + super.m_cAIFootBaller.m_cStrategy.m_fReceiveBrust) {
               if (super.m_cAIFootBaller.IsUserControled() && super.m_cAIFootBaller.m_bHeadShot) {
                  super.m_cAIFootBaller.SetReactType("glowka");
               } else {
                  super.m_cAIFootBaller.SetReactType("przyjecie_klatka");
                  super.m_cAIFootBaller.m_bHeadShot = false;
               }
            } else if (super.m_cAIFootBaller.IsUserControled() && !super.m_cAIFootBaller.m_bHeadShot) {
               super.m_cAIFootBaller.SetReactType("przyjecie_klatka");
            } else {
               super.m_cAIFootBaller.SetReactType("glowka");
               super.m_cAIFootBaller.m_bHeadShot = true;
            }

            if (bOneTouch) {
               ModOneTouch.Face(super.m_cAIFootBaller); // [mod] tourné vers le but visé
            } else if (!super.m_cAIFootBaller.m_cStrategy.IsForwardToPos(super.m_cAIFootBaller, cBall.GetPosition())
               || fHeighPosDiff > super.m_cAIFootBaller.fHeight + super.m_cAIFootBaller.m_cStrategy.m_fReceiveDown) {
               super.m_cAIFootBaller.m_cStrategy.SetDirToBall(super.m_cAIFootBaller);
            }

            // [mod] délai minimal entre deux têtes (HeadCooldown dans roles.scr), pour l'IA comme pour l'humain :
            // sinon contrôle de la poitrine
            if (super.m_cAIFootBaller.m_bHeadShot && (GameField.m_cBall.m_bLastWasHead || ModMovement.HeadOnCooldown())) {
               super.m_cAIFootBaller.m_bHeadShot = false;
               super.m_cAIFootBaller.SetReactType("przyjecie_klatka");
            }

            this.AttachBall(fHeighPosDiff, fAttachPos, super.m_cAIFootBaller.m_bHeadShot);
            if (bOneTouch) {
               ModOneTouch.Kick(super.m_cAIFootBaller); // [mod] la reprise part au contact
            }

            if (super.m_cAIFootBaller.m_bHeadShot) {
               ModMovement.OnHeader(); // [mod] départ du délai entre deux têtes
               super.m_cAIFootBaller.m_fLastTimeKey_A = 0.0F;
               float fGateDist = super.m_cAIFootBaller.m_cStrategy.GetOppGateDistance(super.m_cAIFootBaller);
               if (fGateDist < super.m_cAIFootBaller.m_cStrategy.m_fMaxShotByHeadDist) {
                  super.m_cAIFootBaller.Shot();
               } else {
                  AIFootBaller cDestFBaller = (AIFootBaller)super.m_cAIFootBaller
                     .m_cStrategy
                     .FindBestFootBaller(super.m_cAIFootBaller, super.m_cAIFootBaller.m_cStrategy.m_fMaxShotByHeadDist);
                  if (cDestFBaller != null) {
                     SoccerGame.game.GetCommentator().CommentHead(false, true);
                     Vector vPassDest = super.m_cAIFootBaller.m_cStrategy.ChosePassPosition(super.m_cAIFootBaller, cDestFBaller);
                     GameField.m_fDistToDest = vPassDest.Distance(super.m_cAIFootBaller.GetPositionVectorVolatile());
                     super.m_cAIFootBaller.Pass(cDestFBaller, vPassDest, true);
                  } else if (!super.m_cAIFootBaller.IsUserControled()) {
                     super.m_cAIFootBaller.SetReactType("przyjecie_klatka");
                  } else {
                     super.m_cAIFootBaller.ForwardKickByHead();
                  }
               }
            }

            // [mod] l'IA rejoue d'habitude aussitôt de la poitrine, ce qui ressemble à une tête. Si la passe reçue était
            // déjà une tête ou un tel jeu en une touche, elle garde le ballon ChestDelay (roles.scr) : pas de chaîne
            super.m_cAIFootBaller.m_bChestReact = false;
            if (!super.m_cAIFootBaller.IsUserControled()
               && !super.m_cAIFootBaller.IsGoalKeeper()
               && super.m_cAIFootBaller.IsContext("Typ_reakcji", "przyjecie_klatka")) {
               if (ModMovement.ChestMustWait(GameField.m_cBall.m_bLastWasHead)) {
                  super.m_cAIFootBaller.m_bHasToInteria = true;
                  super.m_cAIFootBaller.m_bChestReact = true;
               } else {
                  ModMovement.OnChestReceive(super.m_cAIFootBaller);
               }
            }

            super.m_cAIFootBaller.m_bIsFalling = false;
            super.m_cAIFootBaller.m_bHeadShot = false;
            super.Inner();
            super.m_bDone = true;
         }
      }
   }

   void AttachBall(float fHeighPosDiff, float fAttachPos, boolean bHeadShot) {
      super.m_cAIFootBaller.AttachBall(0, 0, null);
      if (GameField.m_cBall.m_bAttached) {
         GameField.m_cBall.SetPosition(new Vector(0.0F, fHeighPosDiff, fAttachPos));
      }

      if (super.m_cAIFootBaller.IsPassDest() && !bHeadShot && GameField.m_cBall.m_cPrevOwner != null && GameField.m_cBall.m_cPrevOwner != super.m_cAIFootBaller
         )
       {
         if (!SoccerModule.m_cMatch.m_bFirstPass) {
            SoccerGame.game.GetCommentator().CommentPassAfter(GameField.m_cBall.m_cPrevOwner, super.m_cAIFootBaller);
         } else {
            SoccerGame.game.GetCommentator().CommentFirstPass(super.m_cAIFootBaller);
         }
      }

      if (SoccerModule.m_cMatch.m_bFirstPass && super.m_cAIFootBaller.IsUserControled()) {
         SoccerGame.game.GetCommentator().CommentFirstPass(super.m_cAIFootBaller);
      }

      SoccerModule.m_cMatch.m_bFirstPass = false;
   }
}
