// [mod] 3.0 : joueur Elephant, sur le modele du taureau (animations et os d'AIBull) ; le plus gros apres le gorille : hitbox plus grande que le taureau (101 x 85)
public class AIElephant extends AIFootBaller {
   void UpdateExtents() {
      super.vMeshExtents = new Vector(108.0F, 92.0F, 108.0F);
      super.UpdateExtents();
   }

   public void OnCreate() {
      super.OnCreate();
      super.m_fBallDribbleDistance = 0.0F;
   }

   public void GoLive() {
      GameObject.LogLine("Jestem w GoLive");
      super.m_currContext.SetValue("Emocje", "Spokojny", super.m_advSpace);
      super.GoLive();
   }
}
