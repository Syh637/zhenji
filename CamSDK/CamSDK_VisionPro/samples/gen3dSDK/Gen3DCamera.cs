using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace gen3d
{
    public class AINSETCCamera
    {
        public AINSETCCamera()
        {
            cam = CameraPro.CreateCamera(CamType.CamPro);
            camInfoVector = new CameraInfoVector();
        }

        ~AINSETCCamera()
        {

        }

        public Camera cam;
        public CameraInfoVector camInfoVector;
    }
}
