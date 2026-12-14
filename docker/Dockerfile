ARG BASE_IMAGE=local/phase1-v1v2-base:a1f243a
FROM ${BASE_IMAGE}

# The previously installed dependency cache is made readable by the host UID.
RUN cp -a /root/.ros/rosdep /opt/pushing-rosdep && chmod -R a+rX /opt/pushing-rosdep
ENTRYPOINT ["/bin/sleep"]
CMD ["infinity"]
