// [mod] arbitre Pingouin : copie d'AIBearReferee, collision de AIPenguin
public class AIPenguinReferee extends AIReferee {
   void UpdateExtents() {
      super.vMeshExtents = new Vector(52.0F, 66.0F, 52.0F);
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
