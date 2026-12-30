from pathlib import Path
import fmpy, re, subprocess, zipfile, uuid
from fmpy.validation import validate_fmu
inc=Path(fmpy.__file__).parent/'c-code'
src=Path('model.cpp').read_text()
hdr=(inc/'fmi2FunctionTypes.h').read_text()
with open('stubs.inc','w') as f:
 for name,args in re.findall(r'typedef\s+fmi2Status\s+(fmi2\w+)TYPE\s*(\([^;]+\));',hdr):
  if name+'(' not in src and name not in ['fmi2StepFinished']:
   ok=name in ('fmi2Terminate','fmi2EnterInitializationMode','fmi2SetupExperiment','fmi2SetDebugLogging')
   print('fmi2Status',name+args,'{return',('fmi2OK' if ok else 'fmi2Error')+';}',file=f)
for name in ['Controller','Milling']:
 mill=name=='Milling'
 # Run in an x64 Visual Studio developer shell.
 subprocess.run(['cl','/nologo','/O2','/EHsc','/std:c++17','/LD','/MT','/I'+str(inc)]
                +(['/DMILL'] if mill else [])+['model.cpp','/Fe:'+name+'.dll'],check=True)
 names=('x y z enabled prevX prevY prevZ removed_mm3 width length thickness pitch radius' if mill else 'targetX targetY targetZ feed x y z remaining').split()
 variables=outputs=''
 for i,key in enumerate(names):
  out=4<=i<=7
  cause='output' if out else ('parameter' if 8<=i<=11 else 'input')
  attrs='variability="fixed"' if cause=='parameter' else 'variability="continuous"'
  start='' if out else f'start="{[0,0,8,1 if mill else 600,0,0,0,0,100,150,24,.5,4][i]}"'
  variables+=f'<ScalarVariable name="{key}" valueReference="{i}" causality="{cause}" {attrs}><Real {start}/></ScalarVariable>'
  if out:outputs+=f'<Unknown index="{i+1}"/>'
 xml=f'<fmiModelDescription fmiVersion="2.0" modelName="{name}" guid="{uuid.uuid4()}"><CoSimulation modelIdentifier="{name}" canHandleVariableCommunicationStepSize="true"/><ModelVariables>{variables}</ModelVariables><ModelStructure><Outputs>{outputs}</Outputs><InitialUnknowns>{outputs}</InitialUnknowns></ModelStructure></fmiModelDescription>'
 with zipfile.ZipFile(name+'.fmu','w',8) as z:
  z.writestr('modelDescription.xml',xml)
  z.write(name+'.dll','binaries/win64/'+name+'.dll')
 issues=validate_fmu(name+'.fmu')
 assert not issues,issues
