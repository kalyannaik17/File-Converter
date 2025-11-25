#include <stdio.h>
#include <limits.h>
#include <stdbool.h>
#include <string.h>

#define MAX 10

int n; // Number of cities
int adj[MAX][MAX]; // Adjacency matrix
int final_path[MAX + 1]; // Stores final path including return to the starting city
bool visited[MAX]; // Tracks visited cities
int final_res = INT_MAX; // Minimum cost

// Function to copy temporary path to the final path
void copyToFinal(int curr_path[]) {
    for (int i = 0; i < n; i++)
        final_path[i] = curr_path[i];
    final_path[n] = curr_path[0]; // Return to starting city
}

// Function to find the minimum edge cost from node i
int firstMin(int i) {
    int min = INT_MAX;
    for (int k = 0; k < n; k++)
        if (adj[i][k] < min && i != k)
            min = adj[i][k];
    return min;
}

// Function to find the second minimum edge cost from node i
int secondMin(int i) {
    int first = INT_MAX, second = INT_MAX;
    for (int j = 0; j < n; j++) {
        if (i == j)
            continue;
        if (adj[i][j] <= first) {
            second = first;
            first = adj[i][j];
        } else if (adj[i][j] < second)
            second = adj[i][j];
    }
    return second;
}

// Recursive function to solve TSP using Branch and Bound
void TSPRec(int curr_bound, int curr_weight, int level, int curr_path[]) {
    if (level == n) {
        // Check if there's a path back to the starting city
        if (adj[curr_path[level - 1]][curr_path[0]] != 0) {
            int curr_res = curr_weight + adj[curr_path[level - 1]][curr_path[0]];
            if (curr_res < final_res) {
                copyToFinal(curr_path);
                final_res = curr_res;
            }
        }
        return;
    }

    for (int i = 0; i < n; i++) {
        if (adj[curr_path[level - 1]][i] != 0 && !visited[i]) {
            int temp = curr_bound;
            curr_weight += adj[curr_path[level - 1]][i];

            // Calculate new lower bound
            if (level == 1)
                curr_bound -= ((firstMin(curr_path[level - 1]) + firstMin(i)) / 2);
            else
                curr_bound -= ((secondMin(curr_path[level - 1]) + firstMin(i)) / 2);

            if (curr_bound + curr_weight < final_res) {
                curr_path[level] = i;
                visited[i] = true;

                // Recur
                TSPRec(curr_bound, curr_weight, level + 1, curr_path);
            }

            // Backtrack
            curr_weight -= adj[curr_path[level - 1]][i];
            curr_bound = temp;

            memset(visited, false, sizeof(visited));
            for (int j = 0; j < level; j++)
                visited[curr_path[j]] = true;
        }
    }
}

// Function that sets up and calls TSPRec
void TSP() {
    int curr_path[MAX + 1];
    int curr_bound = 0;

    memset(curr_path, -1, sizeof(curr_path));
    memset(visited, false, sizeof(visited));

    // Compute initial bound
    for (int i = 0; i < n; i++)
        curr_bound += (firstMin(i) + secondMin(i));

    curr_bound = (curr_bound % 2 == 1) ? curr_bound / 2 + 1 : curr_bound / 2;

    visited[0] = true;
    curr_path[0] = 0;

    TSPRec(curr_bound, 0, 1, curr_path);
}

int main() {
    printf("Enter number of cities: ");
    scanf("%d", &n);

    printf("Enter the cost matrix (%d x %d):\n", n, n);
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++)
            scanf("%d", &adj[i][j]);

    TSP();

    printf("\nMinimum cost: %d\n", final_res);
    printf("Path Taken: ");
    for (int i = 0; i <= n; i++)
        printf("%d ", final_path[i]);
    printf("\n");

    return 0;
}