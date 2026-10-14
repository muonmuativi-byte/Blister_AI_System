"""Explicit offline worker test. Run with its OpenCV Python, never load pylon/torch/YOLO.

The worker AST executes with all imports removed and camera/model objects replaced.
Only OpenCV annotation/JPEG operations and generated numpy pixels are real.
"""
import argparse
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker',type=Path,required=True)
    args=parser.parse_args()
    import os
    import time
    import cv2
    import numpy as np
    from vision.basler_bridge import BaslerBridge
    from vision.preview_protocol import jpeg_dimensions
    class WithoutImports(ast.NodeTransformer):
        def visit_Import(self,node): return None
        def visit_ImportFrom(self,node): return None
    tree=ast.fix_missing_locations(WithoutImports().visit(ast.parse(args.worker.read_text(encoding='utf-8'))))
    code=compile(tree,str(args.worker),'exec')
    for scenario in ('blister','empty','inference_error','camera_error','open_error'):
        frame=np.zeros((960,1280,3),dtype=np.uint8)
        xy=SimpleNamespace(cpu=lambda:SimpleNamespace(numpy=lambda:np.array([200.,200.,500.,500.])))
        result=SimpleNamespace(orig_shape=(960,1280),boxes=[] if scenario=='empty' else [SimpleNamespace(cls=[0],conf=[.91],xyxy=[xy])])
        model=Mock(names={0:'Blister'})
        model.names={0:'Blister'};model.predict.return_value=[result]
        if scenario=='inference_error':model.predict.side_effect=RuntimeError('offline inference double')
        camera=Mock();camera.IsGrabbing.return_value=True;camera.IsOpen.return_value=True
        camera.GetDeviceInfo.return_value=SimpleNamespace(GetModelName=lambda:'OFFLINE_TEST_ONLY',GetSerialNumber=lambda:'OFFLINE_TEST_ONLY')
        grab=Mock();grab.GrabSucceeded.return_value=True;camera.RetrieveResult.return_value=grab
        if scenario=='camera_error':camera.RetrieveResult.side_effect=RuntimeError('offline camera double')
        if scenario=='open_error':camera.Open.side_effect=RuntimeError('offline open double')
        factory=Mock();factory.EnumerateDevices.return_value=[object()]
        converter=Mock();converter.Convert.return_value.GetArray.return_value=frame
        pylon=SimpleNamespace(TlFactory=SimpleNamespace(GetInstance=lambda:factory),InstantCamera=lambda _:camera,
                              ImageFormatConverter=lambda:converter,PixelType_BGR8packed=1,OutputBitAlignment_MsbAligned=1,
                              GrabStrategy_LatestImageOnly=1,TimeoutHandling_ThrowException=1)
        publisher=Mock();bridge=BaslerBridge(publisher,cv=cv2)
        bridge.close=Mock()
        namespace={'__name__':'offline_worker_test','__file__':str(args.worker),'Path':Path,'os':os,'time':time,
                   'cv2':cv2,'torch':SimpleNamespace(cuda=SimpleNamespace(is_available=lambda:False)),
                   'YOLO':lambda _:model,'pylon':pylon,
                   'BaslerBridge':SimpleNamespace(from_environment=lambda _:bridge)}
        labels=[]
        put_text=cv2.putText
        def annotate(image,text,*rest,**kwargs):
            labels.append(text);return put_text(image,text,*rest,**kwargs)
        with patch.dict(os.environ,{'BLISTER_VISION_PUBLISH_ENABLED':'true'}),patch.object(cv2,'imshow'),patch.object(cv2,'waitKey',return_value=ord('q')),patch.object(cv2,'destroyAllWindows'),patch.object(cv2,'putText',side_effect=annotate),patch('socket.socket.connect',side_effect=AssertionError('Network forbidden')):
            exec(code,namespace)
            try:namespace['main']()
            except RuntimeError:
                if scenario not in ('inference_error','camera_error','open_error'):raise
        camera.Close.assert_called_once();bridge.close.assert_called_once()
        calls=publisher.submit.call_args_list
        if scenario in ('blister','empty'):
            assert len(calls)==2
            value=calls[0].args[0];jpeg=calls[0].kwargs['preview_jpeg']
            assert jpeg_dimensions(jpeg)==(960,720)
            decoded=cv2.imdecode(np.frombuffer(jpeg,dtype=np.uint8),cv2.IMREAD_COLOR)
            assert decoded.shape==(720,960,3)
            assert value['product_id'] is None and value['quality_status']=='NOT_EVALUATED'
            assert value['detection_count']==(1 if scenario=='blister' else 0)
            if scenario=='blister':
                assert any(label=='Blister 0.91' for label in labels)
                assert np.count_nonzero(decoded[135:149,150:280])>0, 'Class/confidence pixels missing'
                assert value['detections'][0]['bbox_xyxy_px']==[200.,200.,500.,500.]
            assert calls[-1].args[0]['camera_status']=='OFFLINE'
            model.predict.assert_called_once()
        else:
            assert calls[-1].args[0]['detection_status']==('ERROR' if scenario=='inference_error' else 'NOT_AVAILABLE')
        print('PASS:',scenario)
    print('5/5 offline worker scenarios PASS; real OpenCV JPEG encode/decode; ZERO camera/model/network access.')


if __name__=='__main__':
    main()
