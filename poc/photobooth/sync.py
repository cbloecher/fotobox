"""Install the local single-photo countdown patch for Photobooth-App 9.2.2."""
from pathlib import Path
import ast
from time import time_ns
import shutil

root = Path(__file__).resolve().parents[2] / "photobooth-app"
site, = (root / ".venv/lib").glob("python*/site-packages")
app = site / "photobooth"
assert (site / "photobooth_app-9.2.2.dist-info").is_dir()
processor = app / "services/processor"
backup = root / f"before-sync-{time_ns()}"
changes = {}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Unexpected installed version: {old[:55]}")
    return text.replace(old, new)


models = processor / "models.py"
field = "    frame_overlay: UiFrameOverlay | None"
changes[models] = replace(models.read_text(), field, field + "\n    countdown_id: str | None = None")

image = processor / "image.py"
source = image.read_text()
if "Single photo: delaying camera request" in source:
    source = (root / "image.py.before-delay").read_text()
source = replace(source, "import logging", "import logging\nimport threading")
source = replace(source, "        # self._validate_job()", """        self._display_ready = threading.Event()
        self._display_lock = threading.Lock()
        self._waiting_for_display = False""")
source = replace(source, """        super().on_enter_counting()

    def on_exit_counting(self):
        super().on_exit_counting()""", """        with self._display_lock:
            self._waiting_for_display = True

    def export(self):
        model = super().export()
        if self._waiting_for_display:
            model.countdown_id = str(self._job_identifier)
            model.duration = self._configuration_set.jobcontrol.countdown_capture
        return model

    def confirm_display(self, countdown_id):
        with self._display_lock:
            if not self._waiting_for_display or countdown_id != str(self._job_identifier):
                return False
            self._waiting_for_display = False
            logger.info("Countdown display confirmed for %s", countdown_id)
            self._display_ready.set()
            return True

    def on_exit_counting(self):
        # The browser owns the clock. A timeout cancels, never triggers a shot.
        self._display_ready.wait(self._configuration_set.jobcontrol.countdown_capture + 10)
        with self._display_lock:
            self._waiting_for_display = False
            if not self._display_ready.is_set():
                raise TimeoutError("No visible countdown confirmed. Photo cancelled.")""")
changes[image] = source
api = app / "routers/api/actions.py"
changes[api] = api.read_text() + '''

@router.post("/countdown-ready/{countdown_id}", status_code=204)
def countdown_ready(countdown_id: str):
    from ...services.processor.image import JobModelImage

    job = container.processing_service._workflow_jobmodel
    if not isinstance(job, JobModelImage) or not job.confirm_display(countdown_id):
        raise HTTPException(status_code=409, detail="No matching pending countdown")
'''
js = site / "web/frontend/assets/IndexPage-DAICpjoP.js"
source = replace(js.read_text(), 'ref:`countdowntimer`,duration:', 'ref:`countdowntimer`,countdownId:m(r).jobmodel.countdown_id,duration:')
source = replace(source, 'props:{duration:{},messageDuration:', 'props:{countdownId:String,duration:{},messageDuration:')
source = replace(source, 'x=()=>{s.value=c.duration,o.value=s.value,', '''x=()=>{
    if(c.countdownId){
        const id=c.countdownId;
        s.value=c.duration;
        o.value=Math.max(c.duration,0.001);
        let frame, cancelled=false;
        b=()=>{cancelled=true;cancelAnimationFrame(frame);o.value=0};
        const visible=()=>!cancelled && document.visibilityState==="visible" && id===c.countdownId;
        function confirm(){
            const smile=document.getElementById("countdown-timer-message");
            if(!visible() || !smile || !smile.getClientRects().length)return;
            fetch("/api/actions/countdown-ready/"+encodeURIComponent(id),{method:"POST"})
                .then(response=>{if(!response.ok)console.warn("Countdown",response.status)})
                .catch(console.error);
        }
        frame=requestAnimationFrame(start=>{
            function tick(now){
                if(cancelled)return;
                const left=c.duration-(now-start)/1000;
                o.value=Math.max(0.001,left);
                if(left>0){frame=requestAnimationFrame(tick);return}
                // Force the final smile and allow Vue and the browser to paint it.
                o.value=0.001;
                frame=requestAnimationFrame(()=>{frame=requestAnimationFrame(confirm)});
            }
            tick(start);
        });
        return;
    }
    s.value=c.duration,o.value=s.value,''')
changes[js] = source

for path, text in changes.items():
    if path.suffix == ".py":
        ast.parse(text)
backup.mkdir()
for path, text in changes.items():
    shutil.copyfile(path, backup / path.name)
    # Replace instead of modifying uv cache hardlinks.
    tmp = path.with_suffix(".sync-tmp")
    tmp.write_text(text)
    tmp.replace(path)
