// SPDX-License-Identifier: MIT

#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

double milliseconds(timeval time) {
  return time.tv_sec * 1000.0 + time.tv_usec / 1000.0;
}

int main(int argc, char** argv) {
  if (argc < 3) {
    std::fprintf(stderr, "usage: process-usage RESULT_PATH COMMAND [ARG...]\n");
    return EXIT_FAILURE;
  }

  const pid_t child = fork();
  if (child < 0) {
    std::perror("fork");
    return EXIT_FAILURE;
  }
  if (child == 0) {
    execvp(argv[2], argv + 2);
    std::perror(argv[2]);
    _exit(127);
  }

  int status = 0;
  rusage usage{};
  pid_t result;
  do {
    result = wait4(child, &status, 0, &usage);
  } while (result < 0 && errno == EINTR);
  if (result < 0) {
    std::perror("wait4");
    return EXIT_FAILURE;
  }

  std::ofstream output(argv[1]);
  output << "{\"userCpuMs\":" << milliseconds(usage.ru_utime)
         << ",\"systemCpuMs\":" << milliseconds(usage.ru_stime)
         << ",\"peakRssKiB\":" << usage.ru_maxrss << "}\n";
  output.close();
  if (!output) {
    std::fprintf(stderr, "failed to write process usage to %s\n", argv[1]);
    return EXIT_FAILURE;
  }
  return WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
}
