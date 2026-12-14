/* IPL Analytics Dashboard — public static edition.
   Renders the precomputed views exported from the local Streamlit dashboard.
   No network calls, no external libraries. */

(function () {
    "use strict";

    var DATA = window.IPL_DATA;

    var OUTCOME_COLORS = {
        "No Results": "#64748B",
        "Wins by Runs": "#22D3EE",
        "Wins by Wickets": "#257DE0",
        "Super Over": "#F2A600"
    };

    var TOSS_COLORS = { "Bat": "#F47230", "Field": "#22D3EE" };

    var RESULT_COLORS = {
        "Runs": "#257DE0",
        "Wickets": "#22D3EE",
        "Super Over": "#F2A600"
    };

    var TEAM_WIN_COLORS = [
        "#8BE9FF", "#75DFFB", "#60D5F7", "#4BCBF3", "#36C0EF",
        "#22B4EA", "#259DE0", "#2B8CD4", "#2F7BC7", "#336BBA",
        "#355CAC", "#37509E", "#37468F", "#363D80", "#343470"
    ];

    var OUTCOMES = [
        { label: "No Results", field: "noResults" },
        { label: "Wins by Runs", field: "runs" },
        { label: "Wins by Wickets", field: "wickets" },
        { label: "Super Over", field: "superOver" }
    ];

    var numberFormat = new Intl.NumberFormat("en-US");

    var state = { seasonKey: null, batter: null, bowler: null };
    var batterPicker = null;
    var bowlerPicker = null;

    function byId(id) { return document.getElementById(id); }

    function escapeHtml(value) {
        return String(value === null || value === undefined ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function formatInt(value) {
        if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
        return numberFormat.format(Number(value));
    }

    function formatFloat(value, digits) {
        var places = digits === undefined ? 2 : digits;
        if (value === null || value === undefined || value === "") return "—";
        var number = Number(value);
        if (Number.isNaN(number)) return "—";
        return number.toFixed(places);
    }

    function shareLabel(share) {
        return (share * 100).toFixed(1) + "%";
    }

    function currentScope() { return DATA.scopes[state.seasonKey]; }

    function showFatalError(title, detail) {
        var shell = document.querySelector(".shell");
        if (!shell) return;
        shell.innerHTML =
            '<div class="error-card"><h3>' + escapeHtml(title) + '</h3><p>' +
            escapeHtml(detail) + '</p><p>The page needs its <code>data.js</code> file next to <code>index.html</code>.</p></div>';
    }

    /* ---------------- Searchable player picker ---------------- */

    function createPicker(host, options) {
        host.classList.add("picker");
        host.innerHTML =
            '<button type="button" class="picker-button" aria-haspopup="listbox" aria-expanded="false">' +
                '<span class="picker-value">Select</span>' +
                '<svg class="chevron" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>' +
            '</button>' +
            '<div class="picker-popover">' +
                '<input class="picker-search" type="text" placeholder="' + escapeHtml(options.placeholder) + '" aria-label="' + escapeHtml(options.placeholder) + '">' +
                '<div class="picker-options" role="listbox"></div>' +
            '</div>';

        var button = host.querySelector(".picker-button");
        var valueElement = host.querySelector(".picker-value");
        var search = host.querySelector(".picker-search");
        var list = host.querySelector(".picker-options");

        var items = [];
        var filtered = [];
        var current = null;
        var active = -1;
        var isOpen = false;

        function paint() {
            if (!filtered.length) {
                list.innerHTML = '<div class="picker-empty">No matching players</div>';
                return;
            }
            var html = "";
            for (var i = 0; i < filtered.length; i += 1) {
                var name = filtered[i];
                html += '<div class="picker-option' + (i === active ? ' active' : '') +
                    '" role="option" aria-selected="' + (name === current ? 'true' : 'false') +
                    '" data-name="' + escapeHtml(name) + '" data-index="' + i + '">' +
                    escapeHtml(name) + '</div>';
            }
            list.innerHTML = html;
            var activeElement = list.querySelector(".picker-option.active");
            if (activeElement && activeElement.scrollIntoView) {
                activeElement.scrollIntoView({ block: "nearest" });
            }
        }

        function setOpen(open) {
            isOpen = open;
            host.classList.toggle("open", open);
            button.setAttribute("aria-expanded", open ? "true" : "false");
            if (open) {
                search.value = "";
                filtered = items.slice();
                active = items.indexOf(current);
                paint();
                search.focus();
            }
            button.classList.toggle("active", open);
        }

        function commit(name) {
            if (!name) return;
            current = name;
            valueElement.textContent = name;
            setOpen(false);
            button.focus();
            options.onChange(name);
        }

        function move(direction) {
            if (!filtered.length) return;
            active = (active + direction + filtered.length) % filtered.length;
            paint();
        }

        button.addEventListener("click", function () {
            setOpen(!isOpen);
        });

        search.addEventListener("input", function () {
            var query = search.value.trim().toLowerCase();
            filtered = query
                ? items.filter(function (name) { return name.toLowerCase().indexOf(query) !== -1; })
                : items.slice();
            active = filtered.length ? 0 : -1;
            paint();
        });

        list.addEventListener("click", function (event) {
            var option = event.target.closest("[data-name]");
            if (option) commit(option.getAttribute("data-name"));
        });

        host.addEventListener("keydown", function (event) {
            if (!isOpen) {
                if (event.key === "ArrowDown" && event.target === button) {
                    event.preventDefault();
                    setOpen(true);
                }
                return;
            }
            if (event.key === "Escape") {
                event.preventDefault();
                setOpen(false);
                button.focus();
            } else if (event.key === "ArrowDown") {
                event.preventDefault();
                move(1);
            } else if (event.key === "ArrowUp") {
                event.preventDefault();
                move(-1);
            } else if (event.key === "Enter") {
                event.preventDefault();
                if (filtered[active]) commit(filtered[active]);
            }
        });

        host.addEventListener("focusout", function () {
            window.setTimeout(function () {
                if (!host.contains(document.activeElement)) setOpen(false);
            }, 0);
        });

        document.addEventListener("pointerdown", function (event) {
            if (isOpen && !host.contains(event.target)) setOpen(false);
        });

        return {
            setItems: function (nextItems, value) {
                items = Array.isArray(nextItems) ? nextItems.slice() : [];
                current = value && items.indexOf(value) !== -1 ? value : (items[0] || null);
                valueElement.textContent = current || "No players";
                button.disabled = !items.length;
                setOpen(false);
            },
            getValue: function () { return current; }
        };
    }

    /* ---------------- Header and season filter ---------------- */

    function renderHeader() {
        var quality = DATA.quality;
        var seasons = DATA.seasons.slice().sort(function (a, b) { return a - b; });
        var firstSeason = seasons.length ? seasons[0] : null;
        var lastSeason = seasons.length ? seasons[seasons.length - 1] : null;
        var seasonText = firstSeason !== null && lastSeason !== null
            ? firstSeason + "–" + lastSeason
            : "seasons unavailable";

        byId("brandSub").textContent =
            formatInt(quality.totalMatches) + " matches · " + seasonText +
            " · ball-by-ball coverage " + formatFloat(quality.coveragePct, 1) + "%";

        var select = byId("seasonSelect");
        var html = '<option value="all">All Seasons</option>';
        DATA.seasons.forEach(function (season) {
            html += '<option value="' + escapeHtml(season) + '">' + escapeHtml(season) + "</option>";
        });
        select.innerHTML = html;
        select.value = state.seasonKey;
    }

    /* ---------------- KPI cards ---------------- */

    function kpiCard(label, value, subtitle, accent, icon, isName) {
        return '<div class="kpi-card ' + escapeHtml(accent) + '">' +
            '<div class="kpi-head">' +
                '<div class="kpi-label">' + escapeHtml(label) + '</div>' +
                '<div class="kpi-icon">' + icon + '</div>' +
            '</div>' +
            '<div class="kpi-value' + (isName ? " is-name" : "") + '">' + escapeHtml(value) + '</div>' +
            '<div class="kpi-sub">' + escapeHtml(subtitle) + '</div>' +
        '</div>';
    }

    function trophyIcon() {
        return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8v5a4 4 0 0 1-8 0V4Z"/>' +
            '<path d="M8 6H5v2a3 3 0 0 0 3 3"/><path d="M16 6h3v2a3 3 0 0 1-3 3"/>' +
            '<path d="M12 13v5"/><path d="M9 21h6"/><path d="M10 18h4"/></svg>';
    }

    function renderKpis(scope) {
        var winnerValue;
        var winnerSubtitle;

        if (!scope.winner.available || !scope.winner.team) {
            winnerValue = "Champion unavailable";
            winnerSubtitle = scope.winner.note || "No winner is recorded for this scope.";
        } else if (scope.key === "all") {
            winnerValue = scope.winner.team;
            winnerSubtitle = scope.winner.tiedWith.length
                ? "Joint-most titles · " + formatInt(scope.winner.titles) + " final wins with " + scope.winner.tiedWith.join(", ")
                : "Most titles · " + formatInt(scope.winner.titles) + " final-match wins";
        } else {
            winnerValue = scope.winner.team;
            winnerSubtitle = scope.label + (scope.winner.short ? " · " + scope.winner.short : "") + " · final recorded match";
        }

        var orangeValue = scope.orange.name || "—";
        var orangeSubtitle = scope.orange.name
            ? formatInt(scope.orange.value) + " runs · " + scope.label
            : "No batting records · " + scope.label;

        var purpleValue = scope.purple.name || "—";
        var purpleSubtitle = scope.purple.name
            ? formatInt(scope.purple.value) + " wickets · " + scope.label
            : "No bowling records · " + scope.label;

        byId("kpiGrid").innerHTML =
            kpiCard("IPL Winner", winnerValue, winnerSubtitle, "winner", trophyIcon(), true) +
            kpiCard("Orange Cap", orangeValue, orangeSubtitle, "orange", "OC", true) +
            kpiCard("Purple Cap", purpleValue, purpleSubtitle, "purple", "PC", true) +
            kpiCard("Total Sixes", formatInt(scope.sixes),
                "Batsman runs = 6 · " + formatInt(scope.covered) + " of " + formatInt(scope.matches) + " matches",
                "cyan", "6", false) +
            kpiCard("Total Fours", formatInt(scope.fours),
                "Batsman runs = 4 · " + formatInt(scope.covered) + " of " + formatInt(scope.matches) + " matches",
                "blue", "4", false);
    }

    function renderDataStrip(scope) {
        var coverage = scope.matches ? (scope.covered / scope.matches) * 100 : 0;
        byId("dataStrip").innerHTML =
            '<span class="data-pill"><span class="data-dot"></span>Ball-by-ball coverage ' +
                formatInt(scope.covered) + "/" + formatInt(scope.matches) + " matches (" +
                formatFloat(coverage, 1) + "%)</span>" +
            '<span class="data-pill"><span class="data-dot"></span>Canonical source: data/</span>' +
            '<span class="data-pill"><span class="data-dot gold"></span>Season decider: last recorded match</span>' +
            '<span class="data-pill"><span class="data-dot"></span>Rates calculated on legal balls</span>';
    }

    /* ---------------- Batting and bowling panels ---------------- */

    function metaTags(parts) {
        var tags = parts.filter(function (part) {
            return part !== null && part !== undefined && String(part).trim() !== "";
        }).map(function (part) {
            return '<span class="meta-tag">' + escapeHtml(part) + "</span>";
        }).join("");
        return '<div class="player-meta">' + tags + "</div>";
    }

    function metricGrid(metrics) {
        return '<div class="mini-grid">' + metrics.map(function (metric) {
            return '<div class="mini-metric">' +
                '<div class="mini-label">' + escapeHtml(metric[0]) + '</div>' +
                '<div class="mini-value ' + escapeHtml(metric[2]) + '">' + escapeHtml(metric[1]) + '</div>' +
            '</div>';
        }).join("") + "</div>";
    }

    function renderBatting(scope) {
        var player = null;
        for (var i = 0; i < scope.batters.length; i += 1) {
            if (scope.batters[i].name === state.batter) { player = scope.batters[i]; break; }
        }

        if (!player) {
            byId("batterMeta").innerHTML = "";
            byId("batterMetrics").innerHTML = '<div class="panel-note">No batters are available for this season.</div>';
            byId("batterNote").textContent = "";
            return;
        }

        byId("batterMeta").innerHTML = metaTags([player.country, player.role, player.battingStyle]);
        byId("batterMetrics").innerHTML = metricGrid([
            ["Total Runs", formatInt(player.runs), "blue"],
            ["Total Sixes", formatInt(player.sixes), "orange"],
            ["Total Fours", formatInt(player.fours), "cyan"],
            ["Strike Rate", formatFloat(player.strikeRate), "gold"]
        ]);
        byId("batterNote").textContent =
            formatInt(player.balls) + " legal balls faced · " + formatInt(player.matches) +
            " matches with ball-by-ball data · strike rate = runs ÷ balls × 100";
    }

    function renderBowling(scope) {
        var player = null;
        for (var i = 0; i < scope.bowlers.length; i += 1) {
            if (scope.bowlers[i].name === state.bowler) { player = scope.bowlers[i]; break; }
        }

        if (!player) {
            byId("bowlerMeta").innerHTML = "";
            byId("bowlerMetrics").innerHTML = '<div class="panel-note">No bowlers are available for this season.</div>';
            byId("bowlerNote").textContent = "";
            return;
        }

        byId("bowlerMeta").innerHTML = metaTags([player.country, player.role, player.bowlingStyle]);
        byId("bowlerMetrics").innerHTML = metricGrid([
            ["Wickets", formatInt(player.wickets), "purple"],
            ["Economy", formatFloat(player.economy), "cyan"],
            ["Average", formatFloat(player.average), "blue"],
            ["Strike Rate", formatFloat(player.strikeRate), "gold"]
        ]);
        byId("bowlerNote").textContent =
            formatInt(player.legalBalls) + " legal balls · " + formatInt(player.matches) +
            " matches · run outs excluded from wickets · zero denominators shown as —";
    }

    /* ---------------- SVG donut charts ---------------- */

    function donutHtml(rows, colorMap, centerCaption, ariaLabel) {
        var visible = rows.filter(function (row) { return Number(row.count) > 0; });
        var total = visible.reduce(function (sum, row) { return sum + Number(row.count); }, 0);

        if (!total) {
            return '<div class="panel-note" style="margin:auto 0;text-align:center;padding:2.4rem 0">No completed matches for this filter</div>';
        }

        var radius = 78;
        var circumference = 2 * Math.PI * radius;
        var segments = [];
        var percentLabels = [];
        var legendParts = [];
        var cumulative = 0;

        visible.forEach(function (row) {
            var count = Number(row.count);
            var share = count / total;
            var arcLength = Math.max(share * circumference - (visible.length > 1 ? 2.4 : 0), 0.6);
            var rotation = (cumulative / total) * 360;
            var color = colorMap[row.label] || "#64748B";

            segments.push(
                '<circle cx="110" cy="110" r="' + radius + '" fill="none" stroke="' + color +
                '" stroke-width="34" stroke-dasharray="' + arcLength.toFixed(2) + " " + circumference.toFixed(2) +
                '" transform="rotate(' + (rotation - 90).toFixed(2) + ' 110 110)">' +
                '<title>' + escapeHtml(row.label) + ": " + formatInt(count) + " (" + shareLabel(share) + ")</title>" +
                "</circle>"
            );

            if (share >= 0.06) {
                var midAngle = ((cumulative + count / 2) / total) * 2 * Math.PI - Math.PI / 2;
                var x = 110 + Math.cos(midAngle) * radius;
                var y = 110 + Math.sin(midAngle) * radius + 3.5;
                percentLabels.push(
                    '<text class="donut-pct" x="' + x.toFixed(1) + '" y="' + y.toFixed(1) +
                    '" text-anchor="middle">' + shareLabel(share) + "</text>"
                );
            }

            legendParts.push(
                '<span class="legend-item"><i class="legend-dot" style="background:' + color + '"></i>' +
                escapeHtml(row.label) + " <b>" + formatInt(count) + "</b> <em>" + shareLabel(share) + "</em></span>"
            );

            cumulative += count;
        });

        return '<div class="donut-block">' +
            '<svg class="donut" viewBox="0 0 220 220" role="img" aria-label="' + escapeHtml(ariaLabel) + '">' +
                '<circle cx="110" cy="110" r="' + radius + '" fill="none" stroke="rgba(255,255,255,0.035)" stroke-width="34"/>' +
                segments.join("") +
                percentLabels.join("") +
                '<text x="110" y="106" text-anchor="middle" class="donut-total">' + formatInt(total) + "</text>" +
                '<text x="110" y="124" text-anchor="middle" class="donut-caption">' + escapeHtml(centerCaption) + "</text>" +
            "</svg>" +
            '<div class="donut-legend">' + legendParts.join("") + "</div>" +
        "</div>";
    }

    function renderToss(scope) {
        byId("tossChart").innerHTML = donutHtml(
            scope.toss,
            TOSS_COLORS,
            "matches with winner",
            "Toss decision share: " + scope.toss.map(function (row) {
                return row.label + " " + formatInt(row.count);
            }).join(", ")
        );
    }

    function renderResult(scope) {
        byId("resultChart").innerHTML = donutHtml(
            scope.result,
            RESULT_COLORS,
            "wins by result type",
            "Winner result type share: " + scope.result.map(function (row) {
                return row.label + " " + formatInt(row.count);
            }).join(", ")
        );

        var note = "No-result matches are excluded.";
        var superOver = scope.result.filter(function (row) { return row.label === "Super Over"; })
            .reduce(function (sum, row) { return sum + Number(row.count); }, 0);
        if (superOver) {
            note += " " + formatInt(superOver) +
                " tie(s) with a winner are labelled Super Over; the dataset has no super_over column.";
        }
        byId("resultNote").textContent = note;
    }

    /* ---------------- Horizontal bar charts ---------------- */

    function barLegend() {
        return '<div class="bar-legend">' + OUTCOMES.map(function (outcome) {
            return '<span class="legend-item"><i class="legend-dot" style="background:' +
                OUTCOME_COLORS[outcome.label] + '"></i>' + escapeHtml(outcome.label) + "</span>";
        }).join("") + "</div>";
    }

    function renderVenues(scope) {
        var rows = scope.venues;
        if (!rows.length) {
            byId("venueChart").innerHTML = '<div class="panel-note" style="margin:auto 0;text-align:center;padding:3rem 0">No venue data for this filter</div>';
            byId("venueNote").textContent = "";
            return;
        }

        var maxTotal = rows.reduce(function (max, row) { return Math.max(max, Number(row.total)); }, 0);
        var listHtml = rows.map(function (row) {
            var barWidth = maxTotal ? (Number(row.total) / maxTotal) * 100 : 0;
            var segments = OUTCOMES.map(function (outcome) {
                var count = Number(row[outcome.field]);
                if (!count) return "";
                var segmentWidth = Number(row.total) ? (count / Number(row.total)) * 100 : 0;
                return '<span class="vseg" style="width:' + segmentWidth.toFixed(2) + '%;background:' +
                    OUTCOME_COLORS[outcome.label] + '" title="' + escapeHtml(outcome.label) + ": " +
                    formatInt(count) + '"></span>';
            }).join("");

            return '<div class="vrow">' +
                '<div class="vlabel" title="' + escapeHtml(row.venue) + '">' + escapeHtml(row.venue) + "</div>" +
                '<div class="vbar-line">' +
                    '<div class="vbar-track">' +
                        '<div class="vbar" style="width:' + barWidth.toFixed(2) + '%" role="img" aria-label="' +
                            escapeHtml(row.venue) + ": " + formatInt(row.total) + ' matches">' + segments + "</div>" +
                    "</div>" +
                    '<span class="vtotal">' + formatInt(row.total) + "</span>" +
                "</div>" +
            "</div>";
        }).join("");

        byId("venueChart").innerHTML = barLegend() + '<div class="bar-list">' + listHtml + "</div>";

        var shown = rows.length;
        var totalVenues = scope.totalVenues;
        var shownNote = shown < totalVenues
            ? "Top " + formatInt(shown) + " of " + formatInt(totalVenues) + " venues by matches."
            : "All " + formatInt(shown) + " venues shown.";
        byId("venueNote").textContent = shownNote +
            " Super Over includes ties with a recorded winner; the dataset has no explicit super-over flag.";
    }

    function renderTeams(scope) {
        var rows = scope.teams.slice().sort(function (a, b) {
            return b.wins - a.wins || a.team.localeCompare(b.team);
        });

        if (!rows.length || rows[0].wins <= 0) {
            byId("teamsChart").innerHTML = '<div class="panel-note" style="margin:auto 0;text-align:center;padding:3rem 0">No completed matches for this filter</div>';
            byId("teamsNote").textContent = "";
            return;
        }

        var maxWins = rows[0].wins;
        byId("teamsChart").innerHTML = '<div class="bar-list" style="margin-top:2px">' + rows.map(function (row, index) {
            var width = maxWins ? (Number(row.wins) / maxWins) * 100 : 0;
            return '<div class="trow">' +
                '<div class="tlabel" title="' + escapeHtml(row.team) + '">' + escapeHtml(row.team) + "</div>" +
                '<div class="tbar-track">' +
                    '<div class="tbar" style="width:' + width.toFixed(2) + '%;background:' +
                        TEAM_WIN_COLORS[index % TEAM_WIN_COLORS.length] + '" title="' +
                        escapeHtml(row.team) + ": " + formatInt(row.wins) + ' wins"></div>' +
                "</div>" +
                '<div class="tval">' + formatInt(row.wins) + "</div>" +
            "</div>";
        }).join("") + "</div>";

        byId("teamsNote").textContent =
            formatInt(scope.completed) + " completed matches; no-result and abandoned matches do not count as wins. " +
            "Historical franchises are kept separate.";
    }

    /* ---------------- Data quality and methodology ---------------- */

    function badge(status) {
        var tone = status === "PASS" ? "pass" : (status === "WARN" ? "warn" : "fail");
        return '<span class="badge ' + tone + '">' + escapeHtml(status) + "</span>";
    }

    function renderQuality() {
        var quality = DATA.quality;
        var passCount = quality.checks.filter(function (check) { return check.status === "PASS"; }).length;
        var warnCount = quality.checks.filter(function (check) { return check.status === "WARN"; }).length;

        byId("qualitySummaryText").textContent =
            "Data quality & methodology · " + warnCount + " warning(s)";

        var warningsHtml = quality.warnings.length
            ? '<div class="warning-list">' + quality.warnings.map(function (warning) {
                return '<div class="warning"><strong>' + escapeHtml(warning.name) + "</strong><span>" +
                    escapeHtml(warning.detail) + "</span></div>";
            }).join("") + "</div>"
            : "";

        var checksHtml = quality.checks.map(function (check) {
            return "<tr><td>" + escapeHtml(check.name) + "</td><td>" + badge(check.status) +
                "</td><td>" + escapeHtml(check.detail) + "</td></tr>";
        }).join("");

        var coverageHtml = quality.coverage.map(function (row) {
            return "<tr><td>" + escapeHtml(row.season) + '</td><td class="num">' + formatInt(row.matches) +
                '</td><td class="num">' + formatInt(row.covered) + '</td><td class="num">' +
                formatFloat(row.coveragePct, 1) + "%</td></tr>";
        }).join("");

        var reconciliationHtml = quality.reconciliation.map(function (row) {
            return "<tr><td>" + escapeHtml(row.metric) + '</td><td class="num">' + formatInt(row.compared) +
                '</td><td class="num">' + formatInt(row.exact) + '</td><td class="num">' +
                formatFloat(row.exactPct, 2) + '%</td><td class="num">' + formatInt(row.seasonTotal) +
                '</td><td class="num">' + formatInt(row.deliveriesTotal) + "</td></tr>";
        }).join("");

        var schemaHtml = quality.schema.map(function (row) {
            return "<tr><td>" + escapeHtml(row.table) + '</td><td class="num">' + formatInt(row.rows) +
                '</td><td class="num">' + formatInt(row.columns) + '</td><td class="num">' +
                formatInt(row.duplicateRows) + '</td><td class="num">' + formatFloat(row.memoryMb, 2) +
                " MB</td></tr>";
        }).join("");

        byId("qualityBody").innerHTML =
            '<div class="quality-metrics">' +
                '<div class="qmetric"><div class="qmetric-label">Matches in matches.csv</div>' +
                    '<div class="qmetric-value">' + formatInt(quality.totalMatches) + "</div></div>" +
                '<div class="qmetric"><div class="qmetric-label">Ball-by-ball coverage</div>' +
                    '<div class="qmetric-value">' + formatFloat(quality.coveragePct, 1) + "%</div></div>" +
                '<div class="qmetric"><div class="qmetric-label">Validation checks</div>' +
                    '<div class="qmetric-value">' + passCount + " pass · " + warnCount + " warn</div></div>" +
            "</div>" +
            warningsHtml +
            "<h4>Validation checks</h4>" +
            '<div class="table-wrap"><table class="data-table"><thead><tr>' +
                "<th>Check</th><th>Status</th><th>Detail</th>" +
            "</tr></thead><tbody>" + checksHtml + "</tbody></table></div>" +
            "<h4>Delivery coverage by season</h4>" +
            '<div class="table-wrap"><table class="data-table"><thead><tr>' +
                "<th>Season</th><th class=\"num\">Matches</th><th class=\"num\">With deliveries</th><th class=\"num\">Coverage</th>" +
            "</tr></thead><tbody>" + coverageHtml + "</tbody></table></div>" +
            "<h4>Reconciliation with player_season_stats.csv</h4>" +
            '<div class="table-wrap"><table class="data-table"><thead><tr>' +
                "<th>Metric</th><th class=\"num\">Player-seasons compared</th><th class=\"num\">Exact matches</th>" +
                "<th class=\"num\">Exact %</th><th class=\"num\">Season-stats total</th><th class=\"num\">Deliveries total</th>" +
            "</tr></thead><tbody>" + reconciliationHtml + "</tbody></table></div>" +
            "<h4>Table summary</h4>" +
            '<div class="table-wrap"><table class="data-table"><thead><tr>' +
                "<th>Table</th><th class=\"num\">Rows</th><th class=\"num\">Columns</th>" +
                "<th class=\"num\">Duplicate rows</th><th class=\"num\">Memory</th>" +
            "</tr></thead><tbody>" + schemaHtml + "</tbody></table></div>" +
            '<div class="methodology">' +
                "<h4>Canonical source and match coverage</h4>" +
                "<p>The dashboard reads only from <code>data/</code>. The project-root duplicate CSVs are compared by SHA-256 but never loaded or combined. Match-level charts use all matches in <code>matches.csv</code>. Player-level cards and the batting/bowling panels use the ball-by-ball deliveries that are actually present.</p>" +
                "<h4>Batting formulas</h4>" +
                "<ul>" +
                    "<li><strong>Runs</strong> = sum of <code>batsman_runs</code>.</li>" +
                    "<li><strong>Sixes</strong> = count of deliveries where <code>batsman_runs = 6</code>; fours use <code>batsman_runs = 4</code>. <code>total_runs</code> is never used for boundary counts.</li>" +
                    "<li><strong>Balls faced</strong> = deliveries with <code>extra_runs = 0</code>.</li>" +
                    "<li><strong>Strike rate</strong> = runs ÷ balls faced × 100. A zero-ball player shows an em dash rather than a fabricated value.</li>" +
                "</ul>" +
                "<h4>Bowling formulas</h4>" +
                "<ul>" +
                    "<li><strong>Wickets</strong> = wicket deliveries excluding run outs, retired hurt/out and obstructing the field.</li>" +
                    "<li><strong>Legal balls</strong> = deliveries with <code>extra_runs = 0</code>.</li>" +
                    "<li><strong>Economy</strong> = runs conceded ÷ legal overs, where legal overs = legal balls ÷ 6.</li>" +
                    "<li><strong>Average</strong> = runs conceded ÷ wickets.</li>" +
                    "<li><strong>Strike rate</strong> = legal balls ÷ wickets.</li>" +
                    "<li>If wickets are zero, average and strike rate are shown as an em dash. If legal balls are zero, economy is shown as an em dash.</li>" +
                "</ul>" +
                "<h4>Documented schema limitations</h4>" +
                "<p><code>deliveries.csv</code> has no <code>extras_type</code> column. Consequently every extra delivery is treated as illegal and charged to the bowler. Wides/no-balls cannot be separated from byes/leg-byes; balls faced and economy are therefore conservative proxies for the supplied schema. <code>matches.csv</code> has no explicit <code>super_over</code> or final/playoff marker: ties with a recorded winner are labelled <em>Super Over</em>, and the last recorded match of each season is treated as the season decider.</p>" +
                "<h4>Why player_season_stats is not used for KPIs</h4>" +
                "<p>Its season totals do not reconcile with the available ball-by-ball sample (only a small percentage of overlapping batter-season run totals match exactly). Mixing the two sources would produce inconsistent cards and panels, so the dashboard uses deliveries as the single player-level source and shows this reconciliation here. The file is preserved and validated, not discarded.</p>" +
                "<h4>All Seasons behaviour</h4>" +
                "<p>With <em>All Seasons</em>, batting/bowling cards aggregate across all available deliveries, boundary cards show all-time totals, and the winner card shows the team with the most final-match wins (titles).</p>" +
                "<h4>About this public edition</h4>" +
                "<p>This page is a static rendering of the same computed values and formulas as the local Streamlit dashboard. Season and player filters run in the browser; no values are recalculated from a different source. The supplied datasets are preserved unchanged in the project. The files appear to be a simulated/synthetic IPL dataset, so every figure is correct for those files only and is not an official IPL record.</p>" +
            "</div>";
    }

    /* ---------------- State updates ---------------- */

    function updateUrl() {
        if (!window.history || !window.history.replaceState) return;
        try {
            var url = new URL(window.location.href);
            if (state.seasonKey === String(DATA.defaultSeason)) {
                url.searchParams.delete("season");
            } else {
                url.searchParams.set("season", state.seasonKey);
            }
            window.history.replaceState(null, "", url.toString());
        } catch (error) {
            /* URL updates are a convenience only. */
        }
    }

    function renderDashboard() {
        var scope = currentScope();
        if (!scope) {
            showFatalError("The selected season is unavailable", "The data file does not contain the requested season.");
            return;
        }

        state.batter = scope.defaultBatter || (scope.batters[0] ? scope.batters[0].name : null);
        state.bowler = scope.defaultBowler || (scope.bowlers[0] ? scope.bowlers[0].name : null);

        renderKpis(scope);
        renderDataStrip(scope);

        batterPicker.setItems(scope.batters.map(function (player) { return player.name; }), state.batter);
        bowlerPicker.setItems(scope.bowlers.map(function (player) { return player.name; }), state.bowler);

        renderBatting(scope);
        renderBowling(scope);
        renderToss(scope);
        renderVenues(scope);
        renderTeams(scope);
        renderResult(scope);
    }

    function chooseInitialSeason() {
        var fromUrl = null;
        try {
            fromUrl = new URLSearchParams(window.location.search).get("season");
        } catch (error) {
            fromUrl = null;
        }
        if (fromUrl && DATA.scopes[fromUrl]) return fromUrl;
        var fallback = String(DATA.defaultSeason);
        if (DATA.scopes[fallback]) return fallback;
        return Object.keys(DATA.scopes)[0];
    }

    function init() {
        if (!DATA || !DATA.scopes || !DATA.scopes[Object.keys(DATA.scopes)[0]]) {
            showFatalError(
                "The dashboard data could not be loaded",
                "The embedded dataset file is missing or empty."
            );
            return;
        }

        state.seasonKey = chooseInitialSeason();

        renderHeader();
        renderQuality();

        batterPicker = createPicker(byId("batterPicker"), {
            placeholder: "Search batter…",
            onChange: function (name) {
                state.batter = name;
                renderBatting(currentScope());
            }
        });

        bowlerPicker = createPicker(byId("bowlerPicker"), {
            placeholder: "Search bowler…",
            onChange: function (name) {
                state.bowler = name;
                renderBowling(currentScope());
            }
        });

        byId("seasonSelect").addEventListener("change", function (event) {
            var next = event.target.value;
            if (!DATA.scopes[next]) return;
            state.seasonKey = next;
            renderDashboard();
            updateUrl();
        });

        renderDashboard();
    }

    try {
        init();
    } catch (error) {
        if (window.console && window.console.error) window.console.error(error);
        showFatalError(
            "The dashboard encountered an unexpected rendering error",
            error && error.message ? error.message : String(error)
        );
    }
}());
