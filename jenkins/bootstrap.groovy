import hudson.model.Node
import hudson.plugins.git.GitSCM
import hudson.slaves.DumbSlave
import hudson.slaves.JNLPLauncher
import jenkins.model.Jenkins
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition
import org.jenkinsci.plugins.workflow.job.WorkflowJob

def controller = Jenkins.get()
controller.setNumExecutors(0)
controller.save()

if (controller.getNode('traffic-windows') == null) {
    def launcher = new JNLPLauncher()
    launcher.setWebSocket(true)
    def agent = new DumbSlave('traffic-windows', 'D:\\traffic-jenkins-agent', launcher)
    agent.setNumExecutors(1)
    agent.setMode(Node.Mode.EXCLUSIVE)
    agent.setLabelString('traffic-windows')
    controller.addNode(agent)
}

if (controller.getItem('traffic-dashboard') == null) {
    def source = new GitSCM('git://127.0.0.1:9418/traffic.git')
    source.branches[0].setName('*/main')
    def pipeline = new CpsScmFlowDefinition(source, 'Jenkinsfile')
    pipeline.setLightweight(true)
    def job = controller.createProject(WorkflowJob, 'traffic-dashboard')
    job.setDefinition(pipeline)
    job.save()
}
