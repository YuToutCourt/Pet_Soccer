// [mod] 3.0 : joueur Penguin, sur le modele de la poule (animations et os d'AIChicken) ; petit et vif : hitbox plus petite que la poule (60 x 76)
public class AIPenguin extends AIFootBaller {
   void UpdateExtents() {
      super.vMeshExtents = new Vector(52.0F, 66.0F, 52.0F);
      super.UpdateExtents();
   }

   public void OnCreate() {
      super.OnCreate();
      super.m_fBallDribbleDistance = -10.0F;
   }

   public void GoLive() {
      GameObject.LogLine("Jestem w GoLive");
      super.m_currContext.SetValue("Emocje", "Spokojny", super.m_advSpace);
      super.GoLive();
   }
}
