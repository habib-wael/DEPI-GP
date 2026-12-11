# Local Kubernetes deployment

Use the Docker Desktop kubeadm single-node cluster and its default storage class. Verify the desktop-linux Docker context and the docker-desktop kubectl context belong to that local installation. Run VERIFY_KUBERNETES.bat from a complete working copy with Git history and a reachable Docker Engine. The portable Windows ZIP from the earlier baseline predates these files. Command-line equivalent: `python scripts/local_kubernetes.py all`.

The script builds two images tagged with the checked-out Git commit. Build from a clean checkout. Local Docker Desktop kubeadm must see these images. If a rollout reports ImagePullBackOff, compare the image name and tag in the pod events with the local images and verify the cluster type. The workflow needs no external image registry. It applies resources in the traffic-dashboard namespace, retains its persistent volume and leaves the dashboard available. The current deployment uses 1 GiB of persistent storage. The first run needs network access for base images and Python packages.

## Demonstration

1. The deployment creates a simulator, a Flask backend and an Nginx frontend. The init container atomically seeds an empty claim on first use. The simulator mounts it read-write; all backend replicas mount it read-only. Recreate strategy keeps normal simulator rollouts from starting an overlapping writer.
2. Nginx uses the backend Service for discovery. Readiness checks require readable traffic data. The /health endpoint is the backend liveness probe. Resource requests and limits are set on all long-running containers.
3. The acceptance command scales backend from one to three, waits for rollout, checks the dashboard and a new five-road summary through Nginx, then queries each API pod for the same complete historical reading. It checks the single simulator count and restores the initial replica count in a finally block. Save the PASS line as runtime evidence.
4. To view the dashboard, run `kubectl --context docker-desktop -n traffic-dashboard port-forward svc/nginx 8082:8081` and open http://127.0.0.1:8082/. Stop port forwarding with Ctrl+C.
5. To inspect a failed run, use `kubectl --context docker-desktop -n traffic-dashboard get pods,pvc,svc` and `kubectl --context docker-desktop -n traffic-dashboard get events --sort-by=.metadata.creationTimestamp`. A pending PVC needs a default storage provisioner. The deployment assumes a single node for shared ReadWriteOnce storage. Reassess storage before multi-node deployment.

## Optional autoscaling

After the manual scaling demo, verify `kubectl --context docker-desktop top pods -n traffic-dashboard` returns CPU usage. Apply `kubectl --context docker-desktop apply -f k8s/optional/backend-hpa.yaml` and inspect `kubectl --context docker-desktop -n traffic-dashboard get hpa`. The optional HPA uses backend CPU requests, targets 70% and permits 1-3 API replicas. Keep the simulator at one. Manual scaling verification and the initial Jenkins job assume the HPA has not been enabled. Automatic scaling needs a functioning metrics API and a separate load demonstration.

## Jenkins handoff

The Jenkinsfile runs checkout, installs dependencies, executes the unit tests, builds both images, applies the versioned manifests and runs the same live acceptance check. Its Windows agent label is traffic-windows. The agent needs Python, Git, Docker, kubectl and access to the same local cluster and image store. Validate both contexts from the Jenkins agent account. Configure a Pipeline from SCM job for the team's trusted main branch with Jenkinsfile as the script path. SCM polling checks for changes every five minutes. For a private repository use a Jenkins-managed checkout credential. The first successful build and one subsequent SCM-triggered update are required to mark CI/CD verified. A registry-enabled or external deployment is a separate configuration step.
The Windows launcher saves its latest output in kubernetes-last-run.txt. To verify an existing deployment without rebuilding or reapplying it, run VERIFY_KUBERNETES.bat verify.
