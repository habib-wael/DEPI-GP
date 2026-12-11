FROM jenkins/jenkins:lts-jdk21
RUN jenkins-plugin-cli --plugins workflow-aggregator git timestamper
COPY bootstrap.groovy /usr/share/jenkins/ref/init.groovy.d/traffic.groovy.override
