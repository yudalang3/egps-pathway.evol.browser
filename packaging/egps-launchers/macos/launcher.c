#include <mach-o/dyld.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    char executable[PATH_MAX];
    char resolved[PATH_MAX];
    uint32_t size = sizeof(executable);
    if (_NSGetExecutablePath(executable, &size) != 0 || !realpath(executable, resolved)) {
        perror("Resolve eGPS launcher");
        return 1;
    }
    char *separator = strrchr(resolved, '/');
    if (!separator) return 1;
    *separator = '\0';
    if (chdir(resolved) != 0) {
        perror("Enter eGPS bundle");
        return 1;
    }
    char **arguments = calloc((size_t)argc + 2, sizeof(char *));
    if (!arguments) return 1;
    arguments[0] = "/bin/sh";
    arguments[1] = "../Resources/script";
    for (int index = 1; index < argc; index++) arguments[index + 1] = argv[index];
    execv(arguments[0], arguments);
    perror("Launch eGPS");
    free(arguments);
    return 1;
}
