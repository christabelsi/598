// Chess Game JavaScript

// Global CSRF token function
function getCsrfToken() {
    // Try multiple methods to get CSRF token
    let token = null;
    
    // Try jQuery first (if available)
    if (typeof $ !== 'undefined') {
        token = $('[name=csrfmiddlewaretoken]').val();
        if (!token) {
            token = $('meta[name=csrf-token]').attr('content');
        }
    }
    
    // Fallback to vanilla JavaScript
    if (!token) {
        const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
        if (csrfInput) {
            token = csrfInput.value;
        }
    }
    
    if (!token) {
        const csrfMeta = document.querySelector('meta[name=csrf-token]');
        if (csrfMeta) {
            token = csrfMeta.getAttribute('content');
        }
    }
    
    return token;
}

$(document).ready(function() {
    // Set up AJAX to include CSRF token
    if (typeof $ !== 'undefined' && $.ajaxSetup) {
        $.ajaxSetup({
            beforeSend: function(xhr, settings) {
                if (!(/^http:.*/.test(settings.url) || /^https:.*/.test(settings.url))) {
                    xhr.setRequestHeader("X-CSRFToken", getCsrfToken());
                }
            }
        });
    } else {
        console.error("jQuery not properly loaded or $.ajaxSetup not available");
    }
});

// Global polling interval variable
let pollingInterval = null;

// Start polling for match updates
function startMatchPolling(matchId) {
    if (pollingInterval) {
        clearInterval(pollingInterval);
    }
    
    pollingInterval = setInterval(function() {
        $.ajax({
            url: `/match/${matchId}/update/`,
            method: "GET",
            success: function(data) {
                console.log("Polling response received:", data);

                // Check if redirect is needed (game finished)
                if (data.redirect || data.status === 'finished') {
                    clearInterval(pollingInterval);
                    if (data.message) {
                        alert(data.message);
                    }
                    if (data.redirect_url) {
                        window.location.href = data.redirect_url;
                    }
                    return;
                }

                // Update board and game state if the game is still ongoing
                if (data.board_data) {
                    updateBoard(data.board_data);
                }
                
                // Update move count and turn information
                if (data.move_count !== undefined) {
                    $('#move-count').text('Move count: ' + data.move_count);
                }
                if (data.current_turn) {
                    $('#current-turn').text('Current Turn: ' + data.current_turn);
                }
                if (data.latest_move) {
                    $('#latest-move').text('Latest move: ' + data.latest_move);
                }
            },
            error: function(xhr, status, error) {
                console.error("Error updating match state:", error);
            }
        });
    }, 1000);  // Poll every second
}

// Start polling for available users and match requests
function startMenuPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
    }
    
    pollingInterval = setInterval(function() {
        $.ajax({
            url: '/match/data/',
            method: "GET",
            success: function(data) {
                // Check if user has an active match
                if (data.redirect && data.match_id) {
                    clearInterval(pollingInterval);
                    window.location.href = `/match/${data.match_id}/`;
                    return;
                }

                // Update available users list
                updateAvailableUsers(data.active_users);
                
                // Update match history
                updateMatchHistory(data.matches);
                
                // Update match requests
                updateMatchRequests(data.match_requests);
            },
            error: function(xhr, status, error) {
                console.error("Error updating menu data:", error);
            }
        });
    }, 1000);  // Poll every second
}

// Update the chessboard display
function updateBoard(boardData) {
    console.log("Updating board with data:", boardData);
    
    if (!boardData || !Array.isArray(boardData)) {
        console.error("Invalid board data:", boardData);
        return;
    }
    
    for (let rowIndex = 0; rowIndex < boardData.length; rowIndex++) {
        const row = boardData[rowIndex];
        
        if (!row || typeof row !== 'object') {
            console.error("Invalid row data at index", rowIndex, ":", row);
            continue;
        }
        
        for (let position in row) {
            let $square = $("#square-" + position);
            if ($square.length) {
                // Decode HTML entities for proper display
                const pieceHtml = row[position];
                $square.html(pieceHtml);
            } else {
                console.warn("Square not found:", "square-" + position);
            }
        }
    }
}

// Update available users list
function updateAvailableUsers(users) {
    const $usersList = $('#available-users-list');
    if (!$usersList.length) return;
    
    $usersList.empty();
    
    if (users.length === 0) {
        $usersList.append('<p class="text-muted">No other users online</p>');
        return;
    }
    
    users.forEach(function(user) {
        const userItem = $(`
            <div class="user-item">
                <span>${user.username}</span>
                <button class="btn btn-sm btn-challenge" onclick="sendMatchRequest(${user.id})">
                    Challenge
                </button>
            </div>
        `);
        $usersList.append(userItem);
    });
}

// Update match history table
function updateMatchHistory(matches) {
    const $historyTable = $('#match-history-table tbody');
    if (!$historyTable.length) return;
    
    $historyTable.empty();
    
    matches.forEach(function(match) {
        const opponentName = match.challenger === match.user ? match.opponent : match.challenger;
        const outcome = match.challenger === match.user ? match.challenger_outcome : match.opponent_outcome;
        const statusClass = outcome === 'victory' ? 'text-success' : 
                           outcome === 'defeat' ? 'text-danger' : 'text-warning';
        
        const row = $(`
            <tr>
                <td>${match.id}</td>
                <td>${opponentName}</td>
                <td>${match.total_moves}</td>
                <td class="${statusClass}">${outcome || 'Ongoing'}</td>
                <td>${match.status}</td>
            </tr>
        `);
        $historyTable.append(row);
    });
}

// Update match requests
function updateMatchRequests(requests) {
    const $requestsList = $('#match-requests-list');
    if (!$requestsList.length) return;
    
    $requestsList.empty();
    
    if (requests.length === 0) {
        $requestsList.append('<p class="text-muted">No pending requests</p>');
        return;
    }
    
    requests.forEach(function(request) {
        let requestItem;
        
        if (request.is_sender) {
            // Request sent by current user
            requestItem = $(`
                <div class="request-item">
                    <span>Request sent to ${request.receiver}</span>
                    <button class="btn btn-sm btn-secondary" onclick="handleMatchRequest(${request.id}, 'revoke')">
                        Revoke
                    </button>
                </div>
            `);
        } else {
            // Request received by current user
            requestItem = $(`
                <div class="request-item">
                    <span>Request from ${request.sender}</span>
                    <div>
                        <button class="btn btn-sm btn-challenge" onclick="handleMatchRequest(${request.id}, 'accept')">
                            Accept
                        </button>
                        <button class="btn btn-sm btn-decline" onclick="handleMatchRequest(${request.id}, 'decline')">
                            Decline
                        </button>
                    </div>
                </div>
            `);
        }
        
        $requestsList.append(requestItem);
    });
}

// Send a match request to another user
function sendMatchRequest(userId) {
    console.log('Sending match request to user:', userId);
    console.log('CSRF Token:', getCsrfToken());
    
    $.ajax({
        url: `/match/request/${userId}/`,
        method: "POST",
        data: {
            'csrfmiddlewaretoken': getCsrfToken()
        },
        success: function(response) {
            console.log('Match request response:', response);
            if (response.status === 'success') {
                showMessage('success', response.message);
                // Trigger a manual refresh of the menu data
                setTimeout(function() {
                    // Force an immediate update of menu data
                    $.ajax({
                        url: '/match/data/',
                        method: "GET",
                        success: function(data) {
                            updateAvailableUsers(data.active_users);
                            updateMatchRequests(data.match_requests);
                            updateMatchHistory(data.matches);
                        }
                    });
                }, 500);
            } else {
                showMessage('error', response.message);
            }
        },
        error: function(xhr, status, error) {
            console.error('Match request error:', xhr.responseText);
            showMessage('error', 'Error sending match request: ' + error);
        }
    });
}

// Handle match request (accept, decline, revoke)
function handleMatchRequest(requestId, action) {
    $.ajax({
        url: '/match/handle-request/',
        method: "POST",
        data: {
            'request_id': requestId,
            'action': action,
            'csrfmiddlewaretoken': getCsrfToken()
        },
        success: function(response) {
            if (response.status === 'success') {
                showMessage('success', response.message);
                
                // If match was accepted, redirect to the match
                if (action === 'accept' && response.match_id) {
                    setTimeout(function() {
                        window.location.href = `/match/${response.match_id}/`;
                    }, 1000);
                }
            } else {
                showMessage('error', response.message);
            }
        },
        error: function(xhr, status, error) {
            showMessage('error', 'Error handling match request');
        }
    });
}

// Make a chess move
function makeMove(matchId) {
    const move = $("#move-input").val().trim();
    
    if (!move) {
        showMessage('error', 'Please enter a move');
        return;
    }
    
    $.ajax({
        url: '/match/move/',
        method: "POST",
        data: {
            'match_id': matchId,
            'move': move,
            'csrfmiddlewaretoken': getCsrfToken()
        },
        success: function(response) {
            console.log("Move response received:", response);
            if (response.success) {
                if (response.board_data) {
                    console.log("Updating board with move response data:", response.board_data);
                    updateBoard(response.board_data);
                }
                $("#move-input").val('');
                showMessage('success', 'Move made successfully');
            } else {
                showMessage('error', response.error || 'Invalid move');
            }
        },
        error: function(xhr, status, error) {
            let errorMessage = 'Error making move';
            if (xhr.responseJSON && xhr.responseJSON.error) {
                errorMessage = xhr.responseJSON.error;
            }
            showMessage('error', errorMessage);
        }
    });
}

// Resign from a match
function resignMatch(matchId) {
    if (!confirm("Are you sure you want to resign? This cannot be undone.")) {
        return;
    }
    
    $.ajax({
        url: '/match/resign/',
        method: "POST",
        data: {
            'match_id': matchId,
            'csrfmiddlewaretoken': getCsrfToken()
        },
        success: function(response) {
            if (response.success) {
                clearInterval(pollingInterval);
                alert(response.message);
                if (response.redirect_url) {
                    window.location.href = response.redirect_url;
                }
            } else {
                showMessage('error', 'Error processing resignation');
            }
        },
        error: function(xhr, status, error) {
            showMessage('error', 'Error processing resignation');
        }
    });
}

// Show success/error messages
function showMessage(type, message) {
    const alertClass = type === 'success' ? 'alert-success' : 'alert-danger';
    const alertHtml = `
        <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="close" data-dismiss="alert" aria-label="Close">
                <span aria-hidden="true">&times;</span>
            </button>
        </div>
    `;
    
    // Remove existing alerts
    $('.alert').remove();
    
    // Add new alert at the top of the container
    if ($('.main-container').length) {
        $('.main-container').prepend(alertHtml);
    } else if ($('.container').length) {
        $('.container').prepend(alertHtml);
    } else {
        $('body').prepend(alertHtml);
    }
    
    // Auto-dismiss after 5 seconds
    setTimeout(function() {
        $('.alert').fadeOut();
    }, 5000);
}



// Stop polling when page unloads
$(window).on('beforeunload', function() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
    }
});

