1. Brand Overview
Hira Science College, Haroonabad is an educational institution offering Matric and Intermediate programs (Pre-Medical, Pre-Engineering, and ICS). The design system balances institutional authority with approachability — combining a serious academic tone with warm, accessible UI.

Design Philosophy: "Clear information, dignified presentation, one source of truth."

2. Color Palette
Primary Colors
Role	Variable	Hex	Usage
Ink 900	--ink-900	#101C4D	Darkest navy — main header backgrounds, footer, sidebar
Ink 800	--ink-800	#16225A	Dark navy — secondary dark backgrounds
Navy 800	--navy-800	#1E4AA8	Medium navy — hero gradients, interactive states
Navy 600	--navy-600	#2E5FC7	Light navy — hover states, accents
Accent Colors
Role	Variable	Hex	Usage
Crimson 700	--crimson-700	#C8202F	Primary accent — CTAs, badges, attention elements
Crimson 800	--crimson-800	#9E1722	Darker red — hover states
Crimson 050	--crimson-050	#FBEAEA	Red tint — backgrounds for error/danger states
Gold 500	--gold-500	#E8B923	Primary gold — highlights, CTAs, achievements
Gold 600	--gold-600	#C79A12	Darker gold — hover states
Gold 100	--gold-100	#FBF0CE	Gold tint — backgrounds for warning/achievement states
Neutral Colors
Role	Variable	Hex	Usage
Paper	--paper	#FFFFFF	Main background, cards
Surface Alt	--surface-alt	#EEF2FB	Section backgrounds, alternate panels
Line	--line	#DDE3F2	Borders, dividers
Ink	--ink	#161B2E	Primary text
Ink Muted	--ink-muted	#585F78	Secondary text, descriptions
Shadow	--shadow	0 10px 30px rgba(16,28,77,.10)	Card shadows, dropdowns
Semantic Colors
Role	Variable	Hex	Usage
Good	--good	#2F7A4F	Positive status — paid, present, high scores
Warn	--warn	#C79A12	Warning status — due, attention needed
Bad	--bad	#C8202F	Error status — overdue, absent, critical
3. Typography
Font Families
text
--font-display: 'Montserrat', sans-serif      /* Headings, logos, display text */
--font-body: 'Inter', sans-serif              /* Body copy, UI elements */
--font-mono: 'IBM Plex Mono', monospace       /* Numbers, code, IDs, roll numbers */
Heading Styles
Element	Font	Weight	Size	Line Height	Color
Hero H1	Montserrat	700	45px	1.14	#FFFFFF (or --ink-900)
H2	Montserrat	700	29–34px	1.2	--ink-900
H3	Montserrat	700	18–20px	1.3	--ink-900
H4	Montserrat	600	16px	1.3	--ink-900
H5	Inter	700	13px	1.4	#FFFFFF (in footer)
Body Text
Element	Font	Weight	Size	Line Height	Color
Body	Inter	400	14–15px	1.6	--ink or --ink-muted
Lead	Inter	400	16.5px	1.6	#C9D2E0 (on dark)
Small	Inter	500	10.5–12px	1.4	--ink-muted
Mono	IBM Plex Mono	400–500	11–14px	1.5	--ink-900 or --crimson-700
Eyebrows (Section Labels)
text
Font: Inter (or Montserrat)
Weight: 700
Size: 12.5px
Letter-spacing: 0.09em
Case: Uppercase
Color: --crimson-700
4. Spacing & Layout
Container
text
Max-width: 1180px
Padding: 0 48px (on desktop)
Section Padding
text
Vertical: 72px (standard), 56px (compact), 90px (hero)
Spacing Scale (based on 8px grid)
Token	Value	Usage
4px	4px	Tight spacing, badge padding
6px	6px	Logo chip padding
8px	8px	Small gaps, card padding
10–12px	10–12px	Input padding, button padding
14px	14px	Standard gap (card gaps, grid gaps)
16–18px	16–18px	Card padding, panel padding
20px	20px	Section gaps, timeline items
24px	24px	Panel padding, large gaps
28px	28px	Portal content padding
32px	32px	Topbar padding, section margins
40px	40px	Grid gaps (2-column layouts)
48px	48px	Hero padding, section padding
50px	50px	Grid gaps (hero stats)
5. Components
Buttons
Variant	Background	Text Color	Border	Hover
Gold	--gold-500	--ink-900	none	--gold-600
Crimson	--crimson-700	#FFFFFF	none	--crimson-800
Outline	transparent	--ink-900	1.5px solid --ink-900	--ink-900 bg, white text
Ghost	transparent	--ink-900	1.5px solid --line	--ink-900 border
Danger	--bad	#FFFFFF	none	darken
Button Sizes:

Standard: padding: 10px 20px; border-radius: 9px; font-size: 14px; font-weight: 600

Small: padding: 7px 13px; border-radius: 7px; font-size: 13px

Full: width: 100%

Cards
text
Background: #FFFFFF
Border: 1px solid --line
Border-radius: 14px
Padding: 26px
Box-shadow: --shadow (0 10px 30px rgba(16,28,77,.10))
News Cards
text
Border: 1px solid --line
Border-radius: 14px
Overflow: hidden
Background: #FFFFFF
Thumb: 130px height, gradient background
Body: 20px padding
Badges
Variant	Background	Text Color
Good	#E4F3E9	--good
Warn	--gold-100	--gold-600
Bad	--crimson-050	--bad
Neutral	--surface-alt	--navy-800
Gold Rank	--gold-100	--gold-600
text
Padding: 3px 10px
Border-radius: 20px
Font-size: 11.5px
Font-weight: 700
Forms & Inputs
text
Input: padding 11px 13px
Border: 1.5px solid --line
Border-radius: 8px
Font: --font-body, 14px
Background: #FFFFFF
Focus: border-color --gold-500
Tables
text
Header: font-size 11.5px, uppercase, letter-spacing 0.04em, --ink-muted
Cell padding: 10–12px
Border: bottom 1px solid --line
6. Page Layouts
Public Site
Header (Sticky):

text
Background: rgba(255,255,255,.97) with backdrop blur
Padding: 14px 48px
Border-bottom: 1px solid --line
Hero:

text
Background: linear-gradient(160deg, --ink-900, --navy-800)
Text: white
Padding: 90px 48px 100px
Watermark: right side, opacity .16, grayscale
Sections:

Standard: padding: 72px 0; background: #FFFFFF

Alt: padding: 72px 0; background: --surface-alt

Footer:

text
Background: --ink-900
Text: #C9D2E0
Padding: 56px 48px 28px
Grid: 2fr 1fr 1fr 1fr
Portal
Sidebar:

text
Width: 230px
Background: --ink-900
Color: #FFFFFF
Padding: 24px 16px
Topbar:

text
Background: #FFFFFF
Border-bottom: 1px solid --line
Padding: 16px 32px
Sticky: top: 0
Content:

text
Padding: 28px 32px
Max-width: 1180px
Background: --surface-alt
KPI Row:

text
Grid: 4 columns
Gap: 18px
7. Icon System
All icons use a consistent style:

text
ViewBox: 0 0 24 24
Stroke-width: 1.8
Stroke-linecap: round
Stroke-linejoin: round
Fill: none
Stroke: currentColor
Available Icons:

overview

attendance

results

timetable

fees

announcements

profile

students

teachers

salaries

reports

content

8. Responsive Breakpoints
Desktop (≥ 900px)
Full layout with sidebars, multi-column grids

48px horizontal padding

3–4 column grids

Tablet / Mobile (< 900px)
Navigation collapses (nav hidden on public site)

All grids become single column (grid-template-columns: 1fr)

Login card becomes single column (login-side hidden)

Portal becomes single column (sidebar becomes horizontal scroll)

Hero stats hidden on mobile

9. Special UI Patterns
Attendance Toggle
text
Two buttons: "Present" (green) and "Absent" (red)
Active state: .on class with background color
Child Switcher (Parent View)
text
Horizontal buttons with active state (dark background, white text)
Bell Notifications
text
Position: relative on wrapper
Dropdown: positioned absolute, right 0
Width: 320px
Bar Charts (Attendance Trends)
text
Height: 160px
Bars: gradient from --gold-500 to --gold-600
Border-radius: 6px 6px 0 0
Timetable Grid
text
Grid: 70px + 5 columns
Background: --line for cell borders
Time column: --surface-alt, --font-mono
Modals
text
Overlay: rgba(15,17,20,.55) with backdrop blur
Box: 440px max-width, 92% width, 28px padding
Border-radius: 16px
10. Login Screen
Background: linear-gradient(160deg, --ink-900, --navy-800)

Card:

text
Max-width: 920px
Grid: 1fr 1fr
Border-radius: 20px
Box-shadow: 0 30px 80px rgba(0,0,0,.45)
Login Side:

text
Background: linear-gradient(160deg, --ink-900, --navy-800)
Color: #FFFFFF
Padding: 48px 40px
Watermark: bottom-right, opacity .14
Role Buttons:

text
Border: 1.5px solid --line
Border-radius: 12px
Padding: 18px 14px
Hover: border-color --gold-500, background --gold-100
11. Animation & Transitions
Element	Property	Duration	Easing
Hover states (buttons, links)	all	0.15s	ease
Toast notification	opacity, transform	0.25s	ease
Modal overlay	display	—	—
Sidebar links	background	0.15s	ease
