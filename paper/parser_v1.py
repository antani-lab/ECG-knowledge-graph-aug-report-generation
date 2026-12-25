"""Seven-target sensitivity parser v1.0. A text measurement, not a diagnostic device.
Frozen before scoring the archived reports. No use of arm, patient, diagnosis or model.
"""
import re
import unicodedata

patterns = {
    'atrial_fibrillation':r'atrial fibrillation|a[ -]?fib|af',
    'atrial_flutter':r'atrial flutter|a[ -]?flutter|afl',
    'bradycardia':r'bradycardi[ac]|slow ventricular (?:response|rate)|slow heart rate',
    'tachycardia':r'tachycardi[ac]|rapid ventricular (?:response|rate)|fast heart rate|svt|avnrt|avrt',
    'conduction_abnormality':r'(?:a[ .]?v|atrioventricular|heart|bundle branch|fascicular|bifascicular|trifascicular) (?:conduction )?block|(?:left|right) (?:anterior |posterior )?hemiblock|(?:i?[lr]bbb|lafb|lpfb|avb|ivcd)|(?:intraventricular |av )?conduction (?:abnormalit(?:y|ies)|defect|disturbance|delay)|(?:prolonged|long) pr(?: interval)?|pr(?: interval)? (?:is )?(?:prolonged|prolongation)|av dissociation',
    'infarction':r'infarct(?:ion)?s?|(?:n?stemi|mi)',
    'qt_abnormality':r'(?:long|short|prolonged|shortened|lengthened|abnormal) qtc?|qtc?(?: interval)? (?:is )?(?:prolonged|shortened|long|short|prolongation|abnormality|lengthening)',
}
rules={k:re.compile(r'\b(?:'+v+r')\b') for k,v in patterns.items()}
nonassertion=re.compile(r'\b(?:no|not|neither|nor|without|negative for|absence of|absent|denies|unlikely|rule out|ruled out|exclude|cannot|can t|could|might|may|possible|possibly|probable|probably|potential|suspect(?:ed)?|suggests?|suggestive of|concern for|questionable|uncertain|unclear|consider|if|evaluate for|assess for|check for|differential)\b')
post=re.compile(r'^\s*(?:(?:is|are|was|were|appears?)\s+)?(?:absent|negative|none|no\b|not\b|uncertain|unlikely|ruled out|cannot|possible|suspected|unknown)')
def extract(text):
    text=unicodedata.normalize('NFKC',text).lower()
    text=re.sub(r'[_*\-–—]+',' ',text)
    result=set()
    for clause in re.split(r'[.!?;\n]|\b(?:but|however|although|yet|whereas)\b|,\s*(?=(?:there|the ecg|with|shows?|demonstrates?|reveals?|consistent with)\b)',text):
        clause=' '.join(clause.split())
        for key,rule in rules.items():
            for m in rule.finditer(clause):
                before=clause[:m.start()].split()[-12:]
                after=clause[m.end():].lstrip(' :=,()')
                if nonassertion.search(' '.join(before)) or post.match(after):
                    continue
                result.add(key)
    return result

if __name__=='__main__':
    assert extract('No atrial flutter or atrial fibrillation.')==set()
    assert extract('Possible anterior infarct. Sinus bradycardia.')=={'bradycardia'}
    assert extract('QTc prolongation, RBBB. No tachycardia.')=={'qt_abnormality','conduction_abnormality'}
    assert extract('Atrial flutter with rapid ventricular response.')=={'atrial_flutter','tachycardia'}
    assert extract('ECG:atrial_fibrillation=absent. Normal sinus rhythm.')==set()

