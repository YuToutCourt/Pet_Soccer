public class InputDigital extends InputAction {
   static final int _KEY_MULTI = 255;
   int m_iKeyValue = -1;
   int m_nLeftKey = 203;
   int m_nRightKey = 205;
   int m_nUpKey = 200;
   int m_nDownKey = 208;

   InputDigital(int iDeviceType, int iActionType, int iKeyValue, TeamController controller) {
      super(iDeviceType, iActionType, controller);
      this.m_iKeyValue = iKeyValue;
   }

   void Translate(int iDevice, int iID, boolean bState) {
      if (iDevice == super.m_iDeviceType) {
         if (iID == this.m_iKeyValue || this.m_iKeyValue == 255) {
            AITeam cTeam = super.m_controller.m_cTeam;
            if (cTeam != null) {
               AIFootBaller cFocusFB = (AIFootBaller)cTeam.m_cFocusFBaller;
               switch (super.m_iActionType) {
                  case 0:
                     if (bState) {
                        AIFootBaller cSpecialFB = SoccerModule.m_cMatch.m_cSpecialFB;
                        if (cSpecialFB != null
                           && cSpecialFB.m_cTeam == cTeam
                           && !AIMatch.IsMatchState(0)
                           && cSpecialFB.HasSpecialGoal()
                           && cSpecialFB.HasBall()
                           && (!AIMatch.IsMatchState(7) || SoccerModule.m_cMatch.m_bStartGameWhistleDone)) {
                           cSpecialFB.m_bSpecialFBDest = null;
                           cSpecialFB.PassSpecialBall();
                        }

                        if (cFocusFB != null) {
                           if (cFocusFB.HasBall()) {
                              if (!cFocusFB.Busy()) {
                                 cFocusFB.PassAction();
                              }
                           } else {
                              cFocusFB.CallMethodIn("ChangeActiveInTeam", 0.0F);
                           }
                        }
                     }
                     break;
                  case 1:
                     if (bState) {
                        AIFootBaller cActive = (AIFootBaller)cTeam.m_cActiveFootBaller;
                        ModOneTouch.OnShotKey(cActive); // [mod] reprise en première intention sur un ballon au sol
                        if (cActive != null && !GameField.m_cBall.HasOwner() && cActive.m_cStrategy.CanSetHeadKey(cActive)) {
                           cActive.m_bHeadShot = true;
                        } else if (cFocusFB != null && !cFocusFB.Busy()) {
                           cFocusFB.ShotAction();
                        }
                     }
                     break;
                  case 2:
                     if (bState && cFocusFB != null && cFocusFB.HasBall() && !cFocusFB.Busy()) {
                        cFocusFB.Feint();
                        cFocusFB.m_fLastTimeKey_A = SoccerGame.GetSoccerModule().GetTime();
                     } else if (!GameField.m_cBall.HasOwner()) {
                        AIFootBaller cActive = (AIFootBaller)cTeam.m_cActiveFootBaller;
                        if (cActive != null && cActive.m_cStrategy.CanSetHeadKey(cActive)) {
                           cActive.m_bHeadShot = true;
                        }
                     }
                     break;
                  case 3:
                     if (super.m_iDeviceType == 3) {
                        if (iID == this.m_nUpKey) {
                           if (bState) {
                              super.m_controller._KEY_STATES |= 1;
                           } else {
                              super.m_controller._KEY_STATES &= -2;
                           }

                           if (cFocusFB != null) {
                              cFocusFB.SetKeyChange();
                              cFocusFB.UpdateMovement();
                           }
                        } else if (iID == this.m_nDownKey) {
                           if (bState) {
                              super.m_controller._KEY_STATES |= 4;
                           } else {
                              super.m_controller._KEY_STATES &= -5;
                           }

                           if (cFocusFB != null) {
                              cFocusFB.SetKeyChange();
                              cFocusFB.UpdateMovement();
                           }
                        } else if (iID == this.m_nLeftKey) {
                           if (bState) {
                              super.m_controller._KEY_STATES |= 8;
                           } else {
                              super.m_controller._KEY_STATES &= -9;
                           }

                           if (cFocusFB != null) {
                              cFocusFB.SetKeyChange();
                              cFocusFB.UpdateMovement();
                           }
                        } else if (iID == this.m_nRightKey) {
                           if (bState) {
                              super.m_controller._KEY_STATES |= 2;
                           } else {
                              super.m_controller._KEY_STATES &= -3;
                           }

                           if (cFocusFB != null) {
                              cFocusFB.SetKeyChange();
                              cFocusFB.UpdateMovement();
                           }
                        }
                     }
                     break;
                  case 4:
                     if (bState && cFocusFB != null) {
                        cFocusFB.UseSuper();
                     }
                     break;
                  case 5:
                     if (super.m_iDeviceType == 3) {
                        SelectionDest cSelDest = SoccerModule.m_cMatch.cSpecialBallSel;
                        if (cSelDest != null && cSelDest.IsActive() && cSelDest.m_cTeam == cTeam) {
                           if (iID == this.m_nUpKey) {
                              if (bState) {
                                 super.m_controller._KEY_STATES |= 1;
                              } else {
                                 super.m_controller._KEY_STATES &= -2;
                              }
                           }

                           if (iID == this.m_nDownKey) {
                              if (bState) {
                                 super.m_controller._KEY_STATES |= 4;
                              } else {
                                 super.m_controller._KEY_STATES &= -5;
                              }
                           }

                           if (iID == this.m_nLeftKey) {
                              if (bState) {
                                 super.m_controller._KEY_STATES |= 8;
                              } else {
                                 super.m_controller._KEY_STATES &= -9;
                              }
                           }

                           if (iID == this.m_nRightKey) {
                              if (bState) {
                                 super.m_controller._KEY_STATES |= 2;
                              } else {
                                 super.m_controller._KEY_STATES &= -3;
                              }
                           }

                           cSelDest.UpdateMovement();
                        }
                     }
               }
            }
         }
      }
   }
}
