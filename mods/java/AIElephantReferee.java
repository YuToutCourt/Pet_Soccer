// [mod] arbitre Elephant : copie d'AIBearReferee, collision de AIElephant
public class AIElephantReferee extends AIReferee {
   void UpdateExtents() {
      super.vMeshExtents = new Vector(108.0F, 92.0F, 108.0F);
      super.UpdateExtents();
   }

   public void OnCreate() {
      super.OnCreate();
   }

   public void GoLive() {
      GameObject.LogLine("Jestem w GoLive");
      super.m_currContext.SetValue("Emocje", "Spokojny", super.m_advSpace);
      super.GoLive();
   }
}
